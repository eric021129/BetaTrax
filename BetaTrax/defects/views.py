from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from django.core.mail import send_mail
from .models import Defect, Product
from .serializers import SubmitDefectSerializer, PODefectSerializer, DeveloperDefectSerializer, ProductSerializer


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
def accept_defect(request, pk):
    try:
        defect = Defect.objects.get(pk=pk)
    except Defect.DoesNotExist:
        return Response({'error': 'Defect not found'}, status=status.HTTP_404_NOT_FOUND)
    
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
    serializer = PODefectSerializer(defects, many=True)
    return Response(serializer.data, status=status.HTTP_200_OK)


@api_view(['GET'])
def list_all_products(request):
    products = Product.objects.all()
    serializer = ProductSerializer(products, many=True)
    return Response(serializer.data, status=status.HTTP_200_OK)


@api_view(['GET'])
def list_po_defects(request, product_id):
    try:
        product = Product.objects.get(product_id=product_id)
    except Product.DoesNotExist:
        return Response({'error': 'Product not found'}, status=status.HTTP_404_NOT_FOUND)

    defects = Defect.objects.filter(status__in=['NEW', 'FIXED'], product_id=product_id)
    status_filter = request.query_params.get('status')
    if status_filter:
        defects = defects.filter(status=status_filter.upper())
    serializer = PODefectSerializer(defects, many=True)
    return Response(serializer.data, status=status.HTTP_200_OK)


@api_view(['GET'])
def list_dev_defects(request, product_id):
    try:
        product = Product.objects.get(product_id=product_id)
    except Product.DoesNotExist:
        return Response({'error': 'Product not found'}, status=status.HTTP_404_NOT_FOUND)

    defects = Defect.objects.filter(
        status__in=['OPEN', 'ASSIGNED'],
        product_id=product_id
    )
    status_filter = request.query_params.get('status')
    if status_filter:
        defects = defects.filter(status=status_filter.upper())
    serializer = DeveloperDefectSerializer(defects, many=True)
    return Response(serializer.data, status=status.HTTP_200_OK)


@api_view(['PATCH'])
def assign_defect(request, pk):
    try:
        defect = Defect.objects.get(pk=pk)
    except Defect.DoesNotExist:
        return Response({'error': 'Defect not found'}, status=status.HTTP_404_NOT_FOUND)

    if defect.status != 'OPEN':
        return Response({'error': 'Defect is not in OPEN status'}, status=status.HTTP_400_BAD_REQUEST)

    dev_id = request.data.get('assigned_to')
    if not dev_id:
        return Response({'assigned_to': 'REQUIRED'}, status=status.HTTP_400_BAD_REQUEST)

    if not Product.objects.filter(developer=dev_id, product_id=defect.product_id).exists():
        return Response({'error': 'Developer is not assigned to this product'}, status=status.HTTP_403_FORBIDDEN)
    
    serializer = DeveloperDefectSerializer(defect, data=request.data, partial=True)
    if serializer.is_valid():
        serializer.save(status='ASSIGNED')
        defect.refresh_from_db()
        send_mail(
            subject='Defect Assigned',
            message=f'Defect #{defect.id} has been assigned to {defect.assigned_to}.',
            from_email='betaTrax@test.com',
            recipient_list=[defect.tester_email]
        )
        return Response(serializer.data, status=status.HTTP_200_OK)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['PATCH'])
def fix_defect(request, pk):
    try:
        defect = Defect.objects.get(pk=pk)
    except Defect.DoesNotExist:
        return Response({'error': 'Defect not found'}, status=status.HTTP_404_NOT_FOUND)

    if defect.status != 'ASSIGNED':
        return Response({'error': 'Defect is not in ASSIGNED status'}, status=status.HTTP_400_BAD_REQUEST)

    dev_id = request.data.get('dev_id')
    if not dev_id:
        return Response({'dev_id': 'REQUIRED'}, status=status.HTTP_400_BAD_REQUEST)
    if defect.assigned_to != dev_id:
        return Response({'error': 'Only the assigned developer can fix this defect'}, status=status.HTTP_403_FORBIDDEN)
    
    defect.status = 'FIXED'
    defect.save()
    
    send_mail(
        subject='Defect Fixed',
        message=f'Defect #{defect.id} has been fixed.',
        from_email='betaTrax@test.com',
        recipient_list=[defect.tester_email]
    )
    return Response(DeveloperDefectSerializer(defect).data, status=status.HTTP_200_OK)


@api_view(['PATCH'])
def resolve_defect(request, pk):
    try:
        defect = Defect.objects.get(pk=pk)
    except Defect.DoesNotExist:
        return Response({'error': 'Defect not found'}, status=status.HTTP_404_NOT_FOUND)
    
    if defect.status != 'FIXED':
        return Response({'error': 'Defect is not in FIXED status'}, status=status.HTTP_400_BAD_REQUEST)
    
    defect.status = 'RESOLVED'
    defect.save()
    
    send_mail(
        subject='Defect Resolved',
        message=f'Defect #{defect.id} has been resolved.',
        from_email='betaTrax@test.com',
        recipient_list=[defect.tester_email]
    )
    return Response(PODefectSerializer(defect).data, status=status.HTTP_200_OK)