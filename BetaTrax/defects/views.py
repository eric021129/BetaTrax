from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from django.core.mail import send_mail
from .models import Defect
from .serializers import SubmitDefectSerializer
from .serializers import PODefectSerializer
from .serializers import DeveloperDefectSerializer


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
    
    # Check if severity and priority are provided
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
def list_po_defects(request):
    # PO sees NEW (to evaluate) and FIXED (to resolve)
    defects = Defect.objects.filter(status__in=['NEW', 'FIXED', 'RESOLVED'])
    serializer = PODefectSerializer(defects, many=True)
    return Response(serializer.data, status=status.HTTP_200_OK)

@api_view(['GET'])
def list_dev_defects(request):
    # Developer sees OPEN (to assign) and ASSIGNED (to fix)
    defects = Defect.objects.filter(status__in=['OPEN', 'ASSIGNED'])
    serializer = DeveloperDefectSerializer(defects, many=True)
    return Response(serializer.data, status=status.HTTP_200_OK)


@api_view(['PATCH'])
def assign_defect(request, pk):
    # 1. Find the defect
    try:
        defect = Defect.objects.get(pk=pk)
    except Defect.DoesNotExist:
        return Response({'error': 'Defect not found'}, status=status.HTTP_404_NOT_FOUND)
    
    # 2. Check if the defect is in the right status
    if defect.status != 'OPEN':
        return Response({'error': 'Defect is not in OPEN status'}, status=status.HTTP_400_BAD_REQUEST)
    
    # 3. Check if developer name is provided  ← ADD THIS
    if not request.data.get('assigned_to'):
        return Response({'assigned_to': 'REQUIRED'}, status=status.HTTP_400_BAD_REQUEST)
    
    # 4. Pass the incoming JSON to the developer serializer
    serializer = DeveloperDefectSerializer(defect, data=request.data, partial=True)
    
    # 5. Validate and save
    if serializer.is_valid():
        serializer.save(status='ASSIGNED')
        
        # 6. Send email notification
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
    # 1. Find the defect
    try:
        defect = Defect.objects.get(pk=pk)
    except Defect.DoesNotExist:
        return Response({'error': 'Defect not found'}, status=status.HTTP_404_NOT_FOUND)
    
    # 2. Check if the defect is in the right status
    if defect.status != 'ASSIGNED':
        return Response({'error': 'Defect is not in ASSIGNED status'}, status=status.HTTP_400_BAD_REQUEST)
    
    # 3. No new data needed, developer just marks it as fixed
    defect.status = 'FIXED'
    defect.save()
    
    # 4. Send email notification
    send_mail(
        subject='Defect Fixed',
        message=f'Defect #{defect.id} has been fixed.',
        from_email='betaTrax@test.com',
        recipient_list=[defect.tester_email]
    )
    
    return Response(DeveloperDefectSerializer(defect).data, status=status.HTTP_200_OK)


@api_view(['PATCH'])
def resolve_defect(request, pk):
    # 1. Find the defect
    try:
        defect = Defect.objects.get(pk=pk)
    except Defect.DoesNotExist:
        return Response({'error': 'Defect not found'}, status=status.HTTP_404_NOT_FOUND)
    
    # 2. Check if the defect is in the right status
    if defect.status != 'FIXED':
        return Response({'error': 'Defect is not in FIXED status'}, status=status.HTTP_400_BAD_REQUEST)
    
    # 3. No new data needed, PO just closes it
    defect.status = 'RESOLVED'
    defect.save()
    
    # 4. Send email notification
    send_mail(
        subject='Defect Resolved',
        message=f'Defect #{defect.id} has been resolved.',
        from_email='betaTrax@test.com',
        recipient_list=[defect.tester_email]
    )
    
    return Response(PODefectSerializer(defect).data, status=status.HTTP_200_OK)