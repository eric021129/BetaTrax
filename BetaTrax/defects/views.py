from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from django.core.mail import send_mail
from .models import Defect, Product, ProductOwner, ProductOwnerAndProduct, Developer, DeveloperAndProduct, DuplicateDefect, RejectedDefect, Comment
from .serializers import SubmitDefectSerializer, PODefectSerializer, POListDefectSerializer, DeveloperDefectSerializer, ProductSerializer, CommentSerializer


def _get_request_credential(request):
    return request.data.get('credential') or request.query_params.get('credential')


def _authenticate_product_owner(request, po_id):
    credential = _get_request_credential(request)
    if not credential:
        return None, Response({'credential': 'REQUIRED'}, status=status.HTTP_400_BAD_REQUEST)

    try:
        product_owner = ProductOwner.objects.get(owner_id=po_id)
    except ProductOwner.DoesNotExist:
        return None, Response({'error': 'Product owner not found'}, status=status.HTTP_404_NOT_FOUND)

    if product_owner.credentials != credential:
        return None, Response({'error': 'Invalid credential'}, status=status.HTTP_403_FORBIDDEN)

    return product_owner, None


def _authenticate_developer(request, dev_id):
    credential = _get_request_credential(request)
    if not credential:
        return None, Response({'credential': 'REQUIRED'}, status=status.HTTP_400_BAD_REQUEST)

    try:
        developer = Developer.objects.get(developer_id=dev_id)
    except Developer.DoesNotExist:
        return None, Response({'error': 'Developer not found'}, status=status.HTTP_404_NOT_FOUND)

    if developer.credentials != credential:
        return None, Response({'error': 'Invalid credential'}, status=status.HTTP_403_FORBIDDEN)

    return developer, None


@api_view(['POST'])
def submit_defect(request):
    serializer = SubmitDefectSerializer(data=request.data)
    if serializer.is_valid():
        defect = serializer.save(status='NEW')
        send_mail(
            subject='Defect Submitted',
            message=f'Your defect #{defect.id} has been received.',
            from_email='betaTrax@test.com',
            recipient_list=[defect.tester_email]
        )
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['PATCH'])
def accept_defect(request, po_id, defect_id):
    product_owner, auth_error = _authenticate_product_owner(request, po_id)
    if auth_error:
        return auth_error

    try:
        defect = Defect.objects.get(pk=defect_id)
    except Defect.DoesNotExist:
        return Response({'error': 'Defect not found'}, status=status.HTTP_404_NOT_FOUND)

    owns_defect_product = ProductOwnerAndProduct.objects.filter(
        product_owner=product_owner,
        product__product_id=defect.product_id
    ).exists()
    if not owns_defect_product:
        return Response(
            {'error': 'Defect is not associated with this product owner'},
            status=status.HTTP_403_FORBIDDEN,
        )
    
    if defect.status != 'NEW':
        return Response({'error': 'Defect is not in NEW status'}, status=status.HTTP_400_BAD_REQUEST)
    
    if not request.data.get('severity'):
        return Response({'severity': 'REQUIRED'}, status=status.HTTP_400_BAD_REQUEST)
    if not request.data.get('priority'):
        return Response({'priority': 'REQUIRED'}, status=status.HTTP_400_BAD_REQUEST)
    
    serializer = PODefectSerializer(defect, data=request.data, partial=True)
    if serializer.is_valid():
        serializer.save(status='OPEN')
        send_mail(
            subject='Defect Accepted',
            message=f'Your defect #{defect.id} has been accepted and is now OPEN.',
            from_email='betaTrax@test.com',
            recipient_list=[defect.tester_email]
        )
        return Response(serializer.data, status=status.HTTP_200_OK)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
def list_all_defects(request):
    defects = Defect.objects.all()
    status_filter = request.query_params.get('status') or request.data.get('status')
    if status_filter:
        defects = defects.filter(status=status_filter.upper())
    serializer = PODefectSerializer(defects, many=True)
    return Response(serializer.data, status=status.HTTP_200_OK)


@api_view(['GET'])
def list_all_products(request):
    products = Product.objects.all()
    serializer = ProductSerializer(products, many=True)
    return Response(serializer.data, status=status.HTTP_200_OK)


@api_view(['GET'])
def list_po_defects(request, po_id):
    product_owner, auth_error = _authenticate_product_owner(request, po_id)
    if auth_error:
        return auth_error

    product_ids = ProductOwnerAndProduct.objects.filter(
        product_owner=product_owner
    ).values_list('product__product_id', flat=True)

    defects = Defect.objects.filter(product_id__in=product_ids)
    status_filter = request.query_params.get('status')
    if status_filter:
        defects = defects.filter(status=status_filter.upper())

    serializer = POListDefectSerializer(defects, many=True)
    return Response(serializer.data, status=status.HTTP_200_OK)

@api_view(['GET'])
def list_user_defects(request, user_id):
    if ProductOwner.objects.filter(owner_id=user_id).exists():
        product_owner, auth_error = _authenticate_product_owner(request, user_id)
        if auth_error:
            return auth_error

        product_ids = ProductOwnerAndProduct.objects.filter(
            product_owner=product_owner
        ).values_list('product__product_id', flat=True)

        defects = Defect.objects.filter(product_id__in=product_ids)
        status_filter = request.data.get('status')
        if status_filter:
            defects = defects.filter(status=status_filter.upper())

        serializer = POListDefectSerializer(defects, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    developer, auth_error = _authenticate_developer(request, user_id)
    if auth_error:
        return auth_error

    product_ids = DeveloperAndProduct.objects.filter(
        developer=developer
    ).values_list('product__product_id', flat=True)

    defects = Defect.objects.filter(
        status__in=['OPEN', 'ASSIGNED'],
        product_id__in=product_ids
    )

    serializer = DeveloperDefectSerializer(defects, many=True)
    return Response(serializer.data, status=status.HTTP_200_OK)


@api_view(['PATCH'])
def assign_defect(request, dev_id, defect_id):
    developer, auth_error = _authenticate_developer(request, dev_id)
    if auth_error:
        return auth_error

    try:
        defect = Defect.objects.get(pk=defect_id)
    except Defect.DoesNotExist:
        return Response({'error': 'Defect not found'}, status=status.HTTP_404_NOT_FOUND)

    is_associated = DeveloperAndProduct.objects.filter(
        developer=developer,
        product__product_id=defect.product_id,
    ).exists()
    if not is_associated:
        return Response(
            {'error': 'Defect is not associated with this developer'},
            status=status.HTTP_403_FORBIDDEN,
        )

    if defect.status != 'OPEN':
        return Response({'error': 'Defect is not in OPEN status'}, status=status.HTTP_400_BAD_REQUEST)

    defect.assigned_to = dev_id
    defect.status = 'ASSIGNED'
    defect.save(update_fields=['assigned_to', 'status'])

    send_mail(
        subject='Defect Assigned',
        message=f'Defect #{defect.id} has been assigned to {defect.assigned_to}.',
        from_email='betaTrax@test.com',
        recipient_list=[defect.tester_email]
    )
    return Response(DeveloperDefectSerializer(defect).data, status=status.HTTP_200_OK)


@api_view(['PATCH'])
def fix_defect(request, dev_id, defect_id):
    developer, auth_error = _authenticate_developer(request, dev_id)
    if auth_error:
        return auth_error

    try:
        defect = Defect.objects.get(pk=defect_id)
    except Defect.DoesNotExist:
        return Response({'error': 'Defect not found'}, status=status.HTTP_404_NOT_FOUND)

    is_associated = DeveloperAndProduct.objects.filter(
        developer=developer,
        product__product_id=defect.product_id,
    ).exists()
    if not is_associated:
        return Response(
            {'error': 'Defect is not associated with this developer'},
            status=status.HTTP_403_FORBIDDEN,
        )

    if defect.status != 'ASSIGNED':
        return Response({'error': 'Defect is not in ASSIGNED status'}, status=status.HTTP_400_BAD_REQUEST)

    if defect.assigned_to != dev_id:
        return Response({'error': 'Only the assigned developer can fix this defect'}, status=status.HTTP_403_FORBIDDEN)
    
    defect.status = 'FIXED'
    defect.save(update_fields=['status'])
    
    send_mail(
        subject='Defect Fixed',
        message=f'Defect #{defect.id} has been fixed.',
        from_email='betaTrax@test.com',
        recipient_list=[defect.tester_email]
    )
    return Response(DeveloperDefectSerializer(defect).data, status=status.HTTP_200_OK)


@api_view(['PATCH'])
def resolve_defect(request, po_id, defect_id):
    product_owner, auth_error = _authenticate_product_owner(request, po_id)
    if auth_error:
        return auth_error

    try:
        defect = Defect.objects.get(pk=defect_id)
    except Defect.DoesNotExist:
        return Response({'error': 'Defect not found'}, status=status.HTTP_404_NOT_FOUND)

    owns_defect_product = ProductOwnerAndProduct.objects.filter(
        product_owner=product_owner,
        product__product_id=defect.product_id,
    ).exists()
    if not owns_defect_product:
        return Response(
            {'error': 'Defect is not associated with this product owner'},
            status=status.HTTP_403_FORBIDDEN,
        )
    
    if defect.status != 'FIXED':
        return Response({'error': 'Defect is not in FIXED status'}, status=status.HTTP_400_BAD_REQUEST)
    
    defect.status = 'RESOLVED'
    defect.save(update_fields=['status'])
    
    send_mail(
        subject='Defect Resolved',
        message=f'Defect #{defect.id} has been resolved.',
        from_email='betaTrax@test.com',
        recipient_list=[defect.tester_email]
    )
    return Response(PODefectSerializer(defect).data, status=status.HTTP_200_OK)


@api_view(['PATCH'])
def reject_defect(request, po_id, defect_id):
    product_owner, auth_error = _authenticate_product_owner(request, po_id)
    if auth_error:
        return auth_error

    reject_reason = request.data.get('reason')
    if reject_reason is None or not str(reject_reason).strip():
        return Response({'reason': 'REQUIRED'}, status=status.HTTP_400_BAD_REQUEST)

    try:
        defect = Defect.objects.get(pk=defect_id)
    except Defect.DoesNotExist:
        return Response({'error': 'Defect not found'}, status=status.HTTP_404_NOT_FOUND)

    owns_defect_product = ProductOwnerAndProduct.objects.filter(
        product_owner=product_owner,
        product__product_id=defect.product_id,
    ).exists()
    if not owns_defect_product:
        return Response(
            {'error': 'Defect is not associated with this product owner'},
            status=status.HTTP_403_FORBIDDEN,
        )

    if defect.status != 'NEW':
        return Response({'error': 'Defect is not in NEW status'}, status=status.HTTP_400_BAD_REQUEST)

    defect.status = 'REJECTED'
    defect.save(update_fields=['status'])

    RejectedDefect.objects.create(
        defect_id=defect.id,
        reason=str(reject_reason).strip(),
    )

    send_mail(
        subject='Defect Rejected',
        message=f'Defect #{defect.id} has been rejected. Reason: {str(reject_reason).strip()}',
        from_email='betaTrax@test.com',
        recipient_list=[defect.tester_email]
    )
    return Response(PODefectSerializer(defect).data, status=status.HTTP_200_OK)


@api_view(['PATCH'])
def duplicate_defect(request, po_id, defect_id):
    product_owner, auth_error = _authenticate_product_owner(request, po_id)
    if auth_error:
        return auth_error

    original_defect_id = request.data.get('original_defect_id') or request.data.get('original_id')
    if original_defect_id is None:
        return Response({'original_defect_id': 'REQUIRED'}, status=status.HTTP_400_BAD_REQUEST)

    try:
        original_defect_id = int(original_defect_id)
    except (TypeError, ValueError):
        return Response({'original_defect_id': 'MUST_BE_INTEGER'}, status=status.HTTP_400_BAD_REQUEST)

    try:
        defect = Defect.objects.get(pk=defect_id)
    except Defect.DoesNotExist:
        return Response({'error': 'Defect not found'}, status=status.HTTP_404_NOT_FOUND)

    owns_defect_product = ProductOwnerAndProduct.objects.filter(
        product_owner=product_owner,
        product__product_id=defect.product_id,
    ).exists()
    if not owns_defect_product:
        return Response(
            {'error': 'Defect is not associated with this product owner'},
            status=status.HTTP_403_FORBIDDEN,
        )

    if defect.status != 'NEW':
        return Response({'error': 'Defect is not in NEW status'}, status=status.HTTP_400_BAD_REQUEST)

    if original_defect_id == defect.id:
        return Response({'error': 'A defect cannot be a duplicate of itself'}, status=status.HTTP_400_BAD_REQUEST)

    if not Defect.objects.filter(pk=original_defect_id).exists():
        return Response({'error': 'Original defect not found'}, status=status.HTTP_404_NOT_FOUND)

    defect.status = 'DUPLICATE'
    defect.save(update_fields=['status'])

    DuplicateDefect.objects.create(
        original_defect_id=original_defect_id,
        duplicate_defect_id=defect.id,
    )

    send_mail(
        subject='Defect Marked as Duplicate',
        message=f'Defect #{defect.id} has been marked as DUPLICATE.',
        from_email='betaTrax@test.com',
        recipient_list=[defect.tester_email]
    )
    return Response(PODefectSerializer(defect).data, status=status.HTTP_200_OK)


# PBI-13: Product Registration by Product Owner
@api_view(['POST'])
def create_product(request, po_id):
    product_owner, auth_error = _authenticate_product_owner(request, po_id)
    if auth_error:
        return auth_error

    serializer = ProductSerializer(data=request.data)
    if serializer.is_valid():
        product = serializer.save()
        ProductOwnerAndProduct.objects.create(product_owner=product_owner, product=product)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
def assign_developer_to_product(request, po_id, product_id):
    product_owner, auth_error = _authenticate_product_owner(request, po_id)
    if auth_error:
        return auth_error

    try:
        product = Product.objects.get(pk=product_id)
    except Product.DoesNotExist:
        return Response({'error': 'Product not found'}, status=status.HTTP_404_NOT_FOUND)

    owns_product = ProductOwnerAndProduct.objects.filter(
        product_owner=product_owner, product=product
    ).exists()
    if not owns_product:
        return Response({'error': 'You do not own this product'}, status=status.HTTP_403_FORBIDDEN)

    dev_id = request.data.get('developer_id')
    if not dev_id:
        return Response({'developer_id': 'REQUIRED'}, status=status.HTTP_400_BAD_REQUEST)

    try:
        developer = Developer.objects.get(developer_id=dev_id)
    except Developer.DoesNotExist:
        return Response({'error': 'Developer not found'}, status=status.HTTP_404_NOT_FOUND)

    if DeveloperAndProduct.objects.filter(developer=developer, product=product).exists():
        return Response({'error': 'Developer already assigned to this product'}, status=status.HTTP_400_BAD_REQUEST)

    DeveloperAndProduct.objects.create(developer=developer, product=product)
    return Response({'message': f'Developer {dev_id} assigned to product {product_id}'}, status=status.HTTP_200_OK)


# PBI-11: Add Comment to Defect
@api_view(['POST'])
def add_comment(request, user_id, defect_id):
    # Determine if the user is a PO or Developer and authenticate
    is_po = ProductOwner.objects.filter(owner_id=user_id).exists()
    is_dev = Developer.objects.filter(developer_id=user_id).exists()

    if not is_po and not is_dev:
        return Response({'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)

    try:
        defect = Defect.objects.get(pk=defect_id)
    except Defect.DoesNotExist:
        return Response({'error': 'Defect not found'}, status=status.HTTP_404_NOT_FOUND)

    if is_po:
        user, auth_error = _authenticate_product_owner(request, user_id)
        if auth_error:
            return auth_error
        is_associated = ProductOwnerAndProduct.objects.filter(
            product_owner=user, product__product_id=defect.product_id
        ).exists()
    else:
        user, auth_error = _authenticate_developer(request, user_id)
        if auth_error:
            return auth_error
        is_associated = DeveloperAndProduct.objects.filter(
            developer=user, product__product_id=defect.product_id
        ).exists()

    if not is_associated:
        return Response({'error': 'You are not associated with this product'}, status=status.HTTP_403_FORBIDDEN)

    text = request.data.get('text')
    if not text or not str(text).strip():
        return Response({'text': 'REQUIRED'}, status=status.HTTP_400_BAD_REQUEST)

    comment = Comment.objects.create(defect=defect, author_id=user_id, text=str(text).strip())
    return Response(CommentSerializer(comment).data, status=status.HTTP_201_CREATED)


@api_view(['GET'])
def list_comments(request, defect_id):
    try:
        defect = Defect.objects.get(pk=defect_id)
    except Defect.DoesNotExist:
        return Response({'error': 'Defect not found'}, status=status.HTTP_404_NOT_FOUND)

    comments = defect.comments.order_by('created_at')
    return Response(CommentSerializer(comments, many=True).data, status=status.HTTP_200_OK)