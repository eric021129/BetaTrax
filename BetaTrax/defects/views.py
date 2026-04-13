from django.contrib.auth import authenticate
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework import status
from django.core.mail import send_mail
from .models import Defect, Product, ProductOwnerAndProduct, DeveloperAndProduct, DuplicateDefect, RejectedDefect, Comment
from .serializers import SubmitDefectSerializer, PODefectSerializer, POListDefectSerializer, DeveloperDefectSerializer, ProductSerializer, CommentSerializer


def notify_tester(defect, new_status):
    if defect.tester_email:
        send_mail(
            subject=f'Defect #{defect.id} Status Update',
            message=f'Defect #{defect.id} ({defect.title}) status changed to {new_status}.',
            from_email='betaTrax@test.com',
            recipient_list=[defect.tester_email],
        )


def cascade_status_to_duplicates(parent_defect, new_status):
    duplicates = DuplicateDefect.objects.filter(original_defect_id=parent_defect.id)
    for dup in duplicates:
        try:
            dup_defect = Defect.objects.get(pk=dup.duplicate_defect_id)
            dup_defect.status = new_status
            dup_defect.save(update_fields=['status'])
            notify_tester(dup_defect, new_status)
        except Defect.DoesNotExist:
            pass


def notify_duplicate_testers(defect, new_status):
    duplicates = DuplicateDefect.objects.filter(original_defect_id=defect.id)
    for dup in duplicates:
        try:
            dup_defect = Defect.objects.get(pk=dup.duplicate_defect_id)
            if dup_defect.tester_email:
                send_mail(
                    subject=f'Defect #{dup_defect.id} - Parent Status Update',
                    message=f'The parent defect #{defect.id} of your duplicate defect #{dup_defect.id} has changed status to {new_status}.',
                    from_email='betaTrax@test.com',
                    recipient_list=[dup_defect.tester_email],
                )
        except Defect.DoesNotExist:
            pass


@api_view(['POST'])
@permission_classes([AllowAny])
def login(request):
    username = request.data.get('username')
    password = request.data.get('password')

    if not username or not password:
        return Response({'error': 'username and password are required'}, status=status.HTTP_400_BAD_REQUEST)

    user = authenticate(username=username, password=password)
    if not user:
        return Response({'error': 'Invalid credentials'}, status=status.HTTP_403_FORBIDDEN)

    token, _ = Token.objects.get_or_create(user=user)

    role = 'unknown'
    if hasattr(user, 'productowner'):
        role = 'product_owner'
    elif hasattr(user, 'developer'):
        role = 'developer'
    elif hasattr(user, 'tester'):
        role = 'tester'

    return Response({'token': token.key, 'role': role}, status=status.HTTP_200_OK)


@api_view(['GET'])
def list_all_products(request):
    if not hasattr(request.user, 'productowner') and not hasattr(request.user, 'developer'):
        return Response({'error': 'Only Product Owners and Developers can list products'}, status=status.HTTP_403_FORBIDDEN)

    products = Product.objects.all()
    serializer = ProductSerializer(products, many=True)
    return Response(serializer.data, status=status.HTTP_200_OK)


@api_view(['POST'])
def create_product(request):
    if not hasattr(request.user, 'productowner'):
        return Response({'error': 'Only Product Owners can create products'}, status=status.HTTP_403_FORBIDDEN)

    product_owner = request.user.productowner

    product_id = request.data.get('product_id')
    name = request.data.get('name', '')
    version = request.data.get('version', '')

    if not product_id:
        return Response({'product_id': 'REQUIRED'}, status=status.HTTP_400_BAD_REQUEST)

    if Product.objects.filter(product_id=product_id).exists():
        return Response({'error': 'Product already exists'}, status=status.HTTP_400_BAD_REQUEST)

    product = Product.objects.create(product_id=product_id, name=name, version=version)
    ProductOwnerAndProduct.objects.create(product_owner=product_owner, product=product)

    return Response(ProductSerializer(product).data, status=status.HTTP_201_CREATED)


@api_view(['GET'])
def list_all_defects(request):
    if not hasattr(request.user, 'productowner') and not hasattr(request.user, 'developer'):
        return Response({'error': 'Only Product Owners and Developers can list defects'}, status=status.HTTP_403_FORBIDDEN)

    defects = Defect.objects.all()
    status_filter = request.query_params.get('status') or request.data.get('status')
    if status_filter:
        defects = defects.filter(status=status_filter.upper())
    serializer = PODefectSerializer(defects, many=True)
    return Response(serializer.data, status=status.HTTP_200_OK)


@api_view(['GET'])
def list_defects_by_status(request, status_filter):
    if not hasattr(request.user, 'productowner') and not hasattr(request.user, 'developer'):
        return Response({'error': 'Only Product Owners and Developers can view defects'}, status=status.HTTP_403_FORBIDDEN)

    defects = Defect.objects.filter(status=status_filter.upper())
    serializer = PODefectSerializer(defects, many=True)
    return Response(serializer.data, status=status.HTTP_200_OK)


@api_view(['POST'])
def submit_defect(request):
    if not hasattr(request.user, 'tester'):
        return Response({'error': 'Only testers can submit defects'}, status=status.HTTP_403_FORBIDDEN)

    product_id = request.data.get('product_id')
    if not Product.objects.filter(product_id=product_id).exists():
        return Response({'error': 'Product not found'}, status=status.HTTP_404_NOT_FOUND)

    serializer = SubmitDefectSerializer(data=request.data)
    if serializer.is_valid():
        defect = serializer.save(status='NEW')
        notify_tester(defect, 'NEW')
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['PATCH'])
def accept_defect(request, defect_id):
    if not hasattr(request.user, 'productowner'):
        return Response({'error': 'Only product owners can accept defects'}, status=status.HTTP_403_FORBIDDEN)

    product_owner = request.user.productowner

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
        notify_tester(defect, 'OPEN')
        cascade_status_to_duplicates(defect, 'OPEN')
        return Response(serializer.data, status=status.HTTP_200_OK)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['PATCH'])
def assign_defect(request, defect_id):
    if not hasattr(request.user, 'developer'):
        return Response({'error': 'Only developers can assign defects'}, status=status.HTTP_403_FORBIDDEN)

    developer = request.user.developer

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

    defect.assigned_to = developer.developer_id
    defect.status = 'ASSIGNED'
    defect.save(update_fields=['assigned_to', 'status'])

    notify_tester(defect, 'ASSIGNED')
    cascade_status_to_duplicates(defect, 'ASSIGNED')
    return Response(DeveloperDefectSerializer(defect).data, status=status.HTTP_200_OK)


@api_view(['PATCH'])
def fix_defect(request, defect_id):
    if not hasattr(request.user, 'developer'):
        return Response({'error': 'Only developers can fix defects'}, status=status.HTTP_403_FORBIDDEN)

    developer = request.user.developer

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

    if defect.assigned_to != developer.developer_id:
        return Response({'error': 'Only the assigned developer can fix this defect'}, status=status.HTTP_403_FORBIDDEN)

    defect.status = 'FIXED'
    defect.save(update_fields=['status'])

    notify_tester(defect, 'FIXED')
    cascade_status_to_duplicates(defect, 'FIXED')
    return Response(DeveloperDefectSerializer(defect).data, status=status.HTTP_200_OK)


@api_view(['PATCH'])
def cannot_reproduce_defect(request, defect_id):
    if not hasattr(request.user, 'developer'):
        return Response({'error': 'Only developers can perform this action'}, status=status.HTTP_403_FORBIDDEN)

    developer = request.user.developer

    try:
        defect = Defect.objects.get(pk=defect_id)
    except Defect.DoesNotExist:
        return Response({'error': 'Defect not found'}, status=status.HTTP_404_NOT_FOUND)

    if defect.status != 'ASSIGNED':
        return Response({'error': 'Defect is not in ASSIGNED status'}, status=status.HTTP_400_BAD_REQUEST)

    if defect.assigned_to != developer.developer_id:
        return Response({'error': 'Only the assigned developer can perform this action'}, status=status.HTTP_403_FORBIDDEN)

    defect.status = 'CANNOT REPRODUCE'
    defect.save(update_fields=['status'])

    notify_tester(defect, 'CANNOT REPRODUCE')
    cascade_status_to_duplicates(defect, 'CANNOT REPRODUCE')
    return Response(DeveloperDefectSerializer(defect).data, status=status.HTTP_200_OK)


@api_view(['PATCH'])
def reopen_defect(request, defect_id):
    if not hasattr(request.user, 'productowner'):
        return Response({'error': 'Only product owners can reopen defects'}, status=status.HTTP_403_FORBIDDEN)

    product_owner = request.user.productowner

    try:
        defect = Defect.objects.get(pk=defect_id)
    except Defect.DoesNotExist:
        return Response({'error': 'Defect not found'}, status=status.HTTP_404_NOT_FOUND)

    if not ProductOwnerAndProduct.objects.filter(product_owner=product_owner, product__product_id=defect.product_id).exists():
        return Response({'error': 'Defect is not associated with this product owner'}, status=status.HTTP_403_FORBIDDEN)

    if defect.status != 'FIXED':
        return Response({'error': 'Defect is not in FIXED status'}, status=status.HTTP_400_BAD_REQUEST)

    defect.status = 'REOPEN'
    defect.assigned_to = ''
    defect.save(update_fields=['status', 'assigned_to'])

    notify_tester(defect, 'REOPEN')
    notify_duplicate_testers(defect, 'REOPEN')
    cascade_status_to_duplicates(defect, 'REOPEN')

    return Response(PODefectSerializer(defect).data, status=status.HTTP_200_OK)


@api_view(['PATCH'])
def resolve_defect(request, defect_id):
    if not hasattr(request.user, 'productowner'):
        return Response({'error': 'Only product owners can resolve defects'}, status=status.HTTP_403_FORBIDDEN)

    product_owner = request.user.productowner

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

    notify_tester(defect, 'RESOLVED')
    cascade_status_to_duplicates(defect, 'RESOLVED')
    return Response(PODefectSerializer(defect).data, status=status.HTTP_200_OK)


@api_view(['PATCH'])
def reject_defect(request, defect_id):
    if not hasattr(request.user, 'productowner'):
        return Response({'error': 'Only product owners can reject defects'}, status=status.HTTP_403_FORBIDDEN)

    product_owner = request.user.productowner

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

    notify_tester(defect, 'REJECTED')
    cascade_status_to_duplicates(defect, 'REJECTED')
    return Response(PODefectSerializer(defect).data, status=status.HTTP_200_OK)


@api_view(['PATCH'])
def duplicate_defect(request, defect_id):
    # Check user is a PO
    if not hasattr(request.user, 'productowner'):
        return Response({'error': 'Only Product Owners can perform this action'}, status=status.HTTP_403_FORBIDDEN)

    product_owner = request.user.productowner

    # Get the defect
    try:
        defect = Defect.objects.get(pk=defect_id)
    except Defect.DoesNotExist:
        return Response({'error': 'Defect not found'}, status=status.HTTP_404_NOT_FOUND)

    # Check PO owns this product
    if not ProductOwnerAndProduct.objects.filter(product_owner=product_owner, product__product_id=defect.product_id).exists():
        return Response({'error': 'Not your product'}, status=status.HTTP_403_FORBIDDEN)

    # Must be NEW
    if defect.status != 'NEW':
        return Response({'error': 'Defect is not in NEW status'}, status=status.HTTP_400_BAD_REQUEST)

    # Get and validate parent defect ID
    parent_id = request.data.get('parent_defect_id')
    if parent_id is None:
        return Response({'parent_defect_id': 'REQUIRED'}, status=status.HTTP_400_BAD_REQUEST)

    try:
        parent_id = int(parent_id)
    except (TypeError, ValueError):
        return Response({'parent_defect_id': 'MUST_BE_INTEGER'}, status=status.HTTP_400_BAD_REQUEST)

    if not Defect.objects.filter(pk=parent_id).exists():
        return Response({'error': 'Parent defect not found'}, status=status.HTTP_404_NOT_FOUND)

    # Update status and link
    defect.status = 'DUPLICATE'
    defect.save(update_fields=['status'])

    DuplicateDefect.objects.create(
        original_defect_id=int(parent_id),
        duplicate_defect_id=defect.id,
    )

    notify_tester(defect, 'DUPLICATE')
    return Response(PODefectSerializer(defect).data, status=status.HTTP_200_OK)


@api_view(['GET', 'POST'])
def comments(request, defect_id):
    try:
        defect = Defect.objects.get(pk=defect_id)
    except Defect.DoesNotExist:
        return Response({'error': 'Defect not found'}, status=status.HTTP_404_NOT_FOUND)

    if not hasattr(request.user, 'productowner') and not hasattr(request.user, 'developer'):
        return Response({'error': 'Only Product Owners and Developers can comment'}, status=status.HTTP_403_FORBIDDEN)

    if request.method == 'GET':
        all_comments = Comment.objects.filter(defect=defect).order_by('created_at')
        serializer = CommentSerializer(all_comments, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    # POST
    text = request.data.get('text')
    if not text or not str(text).strip():
        return Response({'text': 'REQUIRED'}, status=status.HTTP_400_BAD_REQUEST)

    if hasattr(request.user, 'productowner'):
        author_id = request.user.productowner.owner_id
    else:
        author_id = request.user.developer.developer_id

    comment = Comment.objects.create(
        defect=defect,
        author_id=author_id,
        text=str(text).strip(),
    )

    serializer = CommentSerializer(comment)
    return Response(serializer.data, status=status.HTTP_201_CREATED)
