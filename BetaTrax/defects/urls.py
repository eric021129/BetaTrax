from django.urls import path
from . import views

urlpatterns = [
    path('products/register/', views.register_product),  # POST - register a product and link to PO
    path('products/', views.list_products),              # GET  - list all products
    path('defects/all/', views.list_all_defects),        # GET  - all defects
    path('defects/<int:pk>/', views.get_defect),         # GET  - single defect detail
    path('defects/po/', views.list_po_defects),          # GET  - PO's defects (NEW, FIXED, RESOLVED)
    path('defects/dev/', views.list_dev_defects),        # GET  - OPEN and ASSIGNED
    path('defects/submit/', views.submit_defect),
    path('defects/accept/<int:pk>/', views.accept_defect),
    path('defects/assign/<int:pk>/', views.assign_defect),
    path('defects/fix/<int:pk>/', views.fix_defect),
    path('defects/resolve/<int:pk>/', views.resolve_defect),
]