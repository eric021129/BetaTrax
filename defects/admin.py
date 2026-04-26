from django.contrib import admin
from .models import *

admin.site.register(Defect)
admin.site.register(Product)
admin.site.register(ProductOwner)
admin.site.register(ProductOwnerAndProduct)
admin.site.register(Developer)
admin.site.register(DeveloperAndProduct)
admin.site.register(Tester)
admin.site.register(DefectFixEvent)
admin.site.register(DefectReopenEvent)