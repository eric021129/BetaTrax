from django.urls import path
from . import views

urlpatterns = [
    # Products
    path('products/all/', views.list_all_products),

    # Defects - admin view
    path('defects/all/', views.list_all_defects),             # GET  - all defects

    # Defects - product-specific views
    path('<str:product_id>/defects/po/', views.list_po_defects),   # GET  - PO's defects
    path('<str:product_id>/defects/dev/', views.list_dev_defects), # GET  - dev's defects

    # Defect actions
    path('defects/submit/', views.submit_defect),
    path('defects/accept/<int:pk>/', views.accept_defect),
    path('defects/assign/<int:pk>/', views.assign_defect),
    path('defects/fix/<int:pk>/', views.fix_defect),
    path('defects/resolve/<int:pk>/', views.resolve_defect),
]