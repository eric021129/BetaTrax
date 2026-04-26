from django.contrib.auth import authenticate
from django.shortcuts import get_object_or_404
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework import status
from django.core.mail import send_mail
from .models import Defect, Product, ProductOwnerAndProduct, DeveloperAndProduct, DuplicateDefect, RejectedDefect, Comment, Developer, DefectFixEvent, DefectReopenEvent
from .serializers import SubmitDefectSerializer, PODefectSerializer, POListDefectSerializer, DeveloperDefectSerializer, ProductSerializer, CommentSerializer
from .services import classify_developer_effectiveness
from drf_spectacular.utils import extend_schema, OpenApiResponse, inline_serializer
from rest_framework import serializers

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

@extend_schema(
    summary='User login',
    description=(
        'Authenticate a user with username/password and return a token plus the '
        'user role (`product_owner`, `developer`, `tester`, or `unknown`). '
        'No authentication required.'
    ),
    request=inline_serializer(
        name='LoginRequest',
        fields={
            'username': serializers.CharField(),
            'password': serializers.CharField(),
        },
    ),
    responses={
        200: inline_serializer(
            name='LoginResponse',
            fields={
                'token': serializers.CharField(),
                'role': serializers.ChoiceField(choices=['product_owner', 'developer', 'tester', 'unknown']),
            },
        ),
        400: OpenApiResponse(description='Username or password missing'),
        403: OpenApiResponse(description='Invalid credentials'),
    },
    tags=['Authentication'],
)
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

@extend_schema(
    summary='List all products',
    description='Retrieve all products. Accessible to Product Owners and Developers.',
    responses={
        200: ProductSerializer(many=True),
        403: OpenApiResponse(description='Only Product Owners and Developers can list products'),
    },
    tags=['Products'],
)
@api_view(['GET'])
def list_all_products(request):
    if not hasattr(request.user, 'productowner') and not hasattr(request.user, 'developer'):
        return Response({'error': 'Only Product Owners and Developers can list products'}, status=status.HTTP_403_FORBIDDEN)

    products = Product.objects.all()
    serializer = ProductSerializer(products, many=True)
    return Response(serializer.data, status=status.HTTP_200_OK)


@extend_schema(
    summary='Create a new product',
    description='Create a new product. Only Product Owners may perform this action. The product is automatically associated with the calling Product Owner.',
    request=inline_serializer(
        name='CreateProductRequest',
        fields={
            'product_id': serializers.CharField(),
            'name': serializers.CharField(required=False),
            'version': serializers.CharField(required=False),
        },
    ),
    responses={
        201: ProductSerializer,
        400: OpenApiResponse(description='Missing product_id or product already exists'),
        403: OpenApiResponse(description='Only Product Owners can create products'),
    },
    tags=['Products'],
)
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
    if not name:
        return Response({'name': 'REQUIRED'}, status=status.HTTP_400_BAD_REQUEST)
    if not version:
        return Response({'version': 'REQUIRED'}, status=status.HTTP_400_BAD_REQUEST)

    if Product.objects.filter(product_id=product_id).exists():
        return Response({'error': 'Product already exists'}, status=status.HTTP_400_BAD_REQUEST)

    product = Product.objects.create(product_id=product_id, name=name, version=version)
    ProductOwnerAndProduct.objects.create(product_owner=product_owner, product=product)

    return Response(ProductSerializer(product).data, status=status.HTTP_201_CREATED)

@extend_schema(
    summary='List all defects',
    description='Retrieve all defects. Accessible to Product Owners and Developers.',
    responses={
        200: PODefectSerializer(many=True),
        403: OpenApiResponse(description='Only Product Owners and Developers can list defects'),
    },
    tags=['Defects'],
)
@api_view(['GET'])
def list_all_defects(request):
    if not hasattr(request.user, 'productowner') and not hasattr(request.user, 'developer'):
        return Response({'error': 'Only Product Owners and Developers can list defects'}, status=status.HTTP_403_FORBIDDEN)

    defects = Defect.objects.all()
    serializer = PODefectSerializer(defects, many=True)
    return Response(serializer.data, status=status.HTTP_200_OK)

@extend_schema(
    summary='List defects by status',
    description='Retrieve all defects with the given status (e.g. NEW, OPEN, ASSIGNED, FIXED). The status is provided as a URL path parameter.',
    responses={
        200: PODefectSerializer(many=True),
        403: OpenApiResponse(description='Only Product Owners and Developers can view defects'),
    },
    tags=['Defects'],
)
@api_view(['GET'])
def list_defects_by_status(request, status_filter):
    if not hasattr(request.user, 'productowner') and not hasattr(request.user, 'developer'):
        return Response({'error': 'Only Product Owners and Developers can view defects'}, status=status.HTTP_403_FORBIDDEN)

    defects = Defect.objects.filter(status=status_filter.upper())
    serializer = PODefectSerializer(defects, many=True)
    return Response(serializer.data, status=status.HTTP_200_OK)

@extend_schema(
    summary='Submit a new defect',
    description='Tester submits a new defect for an existing product. The defect starts in NEW status. The tester is notified by email when the status changes.',
    request=SubmitDefectSerializer,
    responses={
        201: SubmitDefectSerializer,
        400: OpenApiResponse(description='Validation error in submitted fields'),
        403: OpenApiResponse(description='Only testers can submit defects'),
        404: OpenApiResponse(description='Product not found'),
    },
    tags=['Defects'],
)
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

@extend_schema(
    summary='Accept a defect (PO)',
    description='Product Owner accepts a defect that is currently in NEW status. Severity and priority must be supplied. Status changes to OPEN. Tester is notified by email.',
    request=inline_serializer(
        name='AcceptDefectRequest',
        fields={
            'severity': serializers.ChoiceField(choices=['LOW', 'MINOR', 'MAJOR', 'CRIT']),
            'priority': serializers.ChoiceField(choices=['LOW', 'MEDIUM', 'HIGH', 'CRIT']),
        },
    ),
    responses={
        200: PODefectSerializer,
        400: OpenApiResponse(description='Defect not in NEW status, or severity/priority missing'),
        403: OpenApiResponse(description='Only PO can accept; or PO does not own the product'),
        404: OpenApiResponse(description='Defect not found'),
    },
    tags=['Defects'],
)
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

@extend_schema(
    summary='Assign a defect to self (Developer)',
    description='Developer claims an OPEN defect, assigning it to themselves. Status changes to ASSIGNED.',
    request=None,
    responses={
        200: DeveloperDefectSerializer,
        400: OpenApiResponse(description='Defect not in OPEN status'),
        403: OpenApiResponse(description='Only developers can assign; or developer not associated with the product'),
        404: OpenApiResponse(description='Defect not found'),
    },
    tags=['Defects'],
)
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

@extend_schema(
    summary='Mark defect as fixed (Developer)',
    description='Developer marks an ASSIGNED defect as FIXED. Records a DefectFixEvent for the developer effectiveness metric. Tester is notified.',
    request=None,
    responses={
        200: DeveloperDefectSerializer,
        400: OpenApiResponse(description='Defect not in ASSIGNED status'),
        403: OpenApiResponse(description='Only developers can fix; or developer is not the assigned developer'),
        404: OpenApiResponse(description='Defect not found'),
    },
    tags=['Defects'],
)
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
    defect.fixed_by = developer
    defect.save(update_fields=['status', 'fixed_by'])

    DefectFixEvent.objects.create(defect=defect, developer=developer)

    notify_tester(defect, 'FIXED')
    cascade_status_to_duplicates(defect, 'FIXED')
    return Response(DeveloperDefectSerializer(defect).data, status=status.HTTP_200_OK)

@extend_schema(
    summary='Mark defect as cannot reproduce (Developer)',
    description='Assigned developer marks a defect as CANNOT REPRODUCE. Status changes accordingly and tester is notified.',
    request=None,
    responses={
        200: DeveloperDefectSerializer,
        400: OpenApiResponse(description='Defect not in ASSIGNED status'),
        403: OpenApiResponse(description='Only developers can perform this; or developer is not the assigned developer'),
        404: OpenApiResponse(description='Defect not found'),
    },
    tags=['Defects'],
)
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

@extend_schema(
    summary='Reopen a fixed defect (PO)',
    description='Product Owner reopens a defect that was previously marked as FIXED. Records a DefectReopenEvent attributed to the developer who last fixed it. Status changes to REOPEN; assigned developer is cleared.',
    request=None,
    responses={
        200: PODefectSerializer,
        400: OpenApiResponse(description='Defect not in FIXED status'),
        403: OpenApiResponse(description='Only PO can reopen; or PO does not own the product'),
        404: OpenApiResponse(description='Defect not found'),
    },
    tags=['Defects'],
)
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

    if defect.fixed_by is not None:
        DefectReopenEvent.objects.create(defect=defect, developer=defect.fixed_by)

    defect.status = 'REOPEN'
    defect.assigned_to = ''
    defect.fixed_by = None
    defect.save(update_fields=['status', 'assigned_to', 'fixed_by'])

    notify_tester(defect, 'REOPEN')
    notify_duplicate_testers(defect, 'REOPEN')
    cascade_status_to_duplicates(defect, 'REOPEN')

    return Response(PODefectSerializer(defect).data, status=status.HTTP_200_OK)

@extend_schema(
    summary='Resolve a fixed defect (PO)',
    description='Product Owner confirms a fix and marks the defect as RESOLVED. Tester is notified.',
    request=None,
    responses={
        200: PODefectSerializer,
        400: OpenApiResponse(description='Defect not in FIXED status'),
        403: OpenApiResponse(description='Only PO can resolve; or PO does not own the product'),
        404: OpenApiResponse(description='Defect not found'),
    },
    tags=['Defects'],
)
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

@extend_schema(
    summary='Reject a defect (PO)',
    description='Product Owner rejects a NEW defect with a written reason. The reason is stored in a RejectedDefect record.',
    request=inline_serializer(
        name='RejectDefectRequest',
        fields={
            'reason': serializers.CharField(),
        },
    ),
    responses={
        200: PODefectSerializer,
        400: OpenApiResponse(description='Defect not in NEW status, or reason missing'),
        403: OpenApiResponse(description='Only PO can reject; or PO does not own the product'),
        404: OpenApiResponse(description='Defect not found'),
    },
    tags=['Defects'],
)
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

@extend_schema(
    summary='Mark defect as duplicate (PO)',
    description='Product Owner marks a NEW defect as a duplicate of another existing defect. Both defects are linked via a DuplicateDefect record. The parent defect ID must be provided.',
    request=inline_serializer(
        name='DuplicateDefectRequest',
        fields={
            'parent_defect_id': serializers.IntegerField(),
        },
    ),
    responses={
        200: PODefectSerializer,
        400: OpenApiResponse(description='Defect not in NEW status, or parent_defect_id missing/invalid'),
        403: OpenApiResponse(description='Only PO can perform this; or PO does not own the product'),
        404: OpenApiResponse(description='Defect or parent defect not found'),
    },
    tags=['Defects'],
)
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

@extend_schema(
    summary='Get or post comments on a defect',
    description=(
        'GET: list all comments on the defect, ordered by creation time. '
        'POST: add a new comment. Both methods are restricted to Product Owners and Developers.'
    ),
    request=inline_serializer(
        name='CommentRequest',
        fields={
            'text': serializers.CharField(),
        },
    ),
    responses={
        200: CommentSerializer(many=True),
        201: CommentSerializer,
        400: OpenApiResponse(description='Comment text missing'),
        403: OpenApiResponse(description='Only Product Owners and Developers can comment'),
        404: OpenApiResponse(description='Defect not found'),
    },
    tags=['Defects'],
)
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

class DeveloperEffectivenessView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary='Classify developer effectiveness',
        description=(
            'Classify a developer based on the ratio of reopened defects to fixed defects. '
            'Returns one of: "Insufficient data" (fewer than 20 fixes), "Good" (ratio < 1/32), '
            '"Fair" (ratio < 1/8), or "Poor" (otherwise).'
        ),
        responses={
            200: inline_serializer(
                name='EffectivenessResponse',
                fields={
                    'developer_id': serializers.CharField(),
                    'classification': serializers.ChoiceField(
                        choices=['Insufficient data', 'Good', 'Fair', 'Poor']
                    ),
                },
            ),
            404: OpenApiResponse(description='Developer not found'),
        },
        tags=['Developer Metrics'],
    )

    def get(self, request, developer_id):
        developer = get_object_or_404(Developer, pk=developer_id)
        return Response({
            'developer_id': developer.developer_id,
            'classification': classify_developer_effectiveness(developer),
        })
