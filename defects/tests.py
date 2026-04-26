from django_tenants.test.cases import TenantTestCase
from django_tenants.test.client import TenantClient
from django.contrib.auth.models import User
from rest_framework import status
from rest_framework.authtoken.models import Token


from defects.models import (
    Defect, Developer, Tester, ProductOwner, Product,
    DeveloperAndProduct, ProductOwnerAndProduct,
    DefectFixEvent, DefectReopenEvent,
)
from defects.services import classify_developer_effectiveness


class ClassifyEffectivenessTest(TenantTestCase):
    """Tests for classify_developer_effectiveness covering all branches."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.tenant_client = TenantClient(cls.tenant)

    def setUp(self):
        # Create a developer (needs an associated User because of OneToOne)
        self.user = User.objects.create_user(username='dev1', password='pass1234')
        self.dev = Developer.objects.create(
            user=self.user,
            developer_id='D001',
            name='Test Dev',
        )
        # Create 32 throwaway defects to attach events to
        self.defects = [
            Defect.objects.create(
                product_id='P1',
                version='1.0',
                title=f'Test defect {i}',
                description='desc',
                steps='steps',
            )
            for i in range(32)
        ]

    def _make_fixes(self, n):
        for d in self.defects[:n]:
            DefectFixEvent.objects.create(defect=d, developer=self.dev)

    def _make_reopens(self, n):
        for d in self.defects[:n]:
            DefectReopenEvent.objects.create(defect=d, developer=self.dev)

    def test_zero_fixes_returns_insufficient_data(self):
        self.assertEqual(
            classify_developer_effectiveness(self.dev),
            "Insufficient data",
        )

    def test_below_20_fixes_returns_insufficient_data(self):
        self._make_fixes(19)
        self.assertEqual(
            classify_developer_effectiveness(self.dev),
            "Insufficient data",
        )

    def test_20_fixes_zero_reopens_returns_good(self):
        self._make_fixes(20)
        self.assertEqual(
            classify_developer_effectiveness(self.dev),
            "Good",
        )

    def test_ratio_at_one_thirtysecond_returns_fair(self):
        # 32 fixes, 1 reopen → ratio = 1/32 = 0.03125
        # Spec: "if ratio < 1/32 → Good", so EXACTLY 1/32 is NOT Good → Fair
        self._make_fixes(32)
        self._make_reopens(1)
        self.assertEqual(
            classify_developer_effectiveness(self.dev),
            "Fair",
        )

    def test_ratio_at_one_eighth_returns_poor(self):
        # 32 fixes, 4 reopens → ratio = 4/32 = 0.125
        # Spec: "if ratio < 1/8 → Fair", so EXACTLY 1/8 is NOT Fair → Poor
        self._make_fixes(32)
        self._make_reopens(4)
        self.assertEqual(
            classify_developer_effectiveness(self.dev),
            "Poor",
        )


class LoginEndpointTest(TenantTestCase):
    """Test the /auth/login/ endpoint."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.tenant_client = TenantClient(cls.tenant)

    def setUp(self):
        # Create a user with a Tester role
        self.user = User.objects.create_user(username='alice', password='pass1234')
        Tester.objects.create(user=self.user, name='Alice')

    def test_login_success(self):
        response = self.tenant_client.post(
            '/auth/login/',
            data={'username': 'alice', 'password': 'pass1234'},
            content_type='application/json',
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('token', response.data)
        self.assertEqual(response.data['role'], 'tester')


def auth_header(user):
    """Returns an HTTP_AUTHORIZATION header for the given user."""
    token, _ = Token.objects.get_or_create(user=user)
    return {'HTTP_AUTHORIZATION': f'Token {token.key}'}

# ============================================================
# Product endpoints
# ============================================================


class ProductEndpointTest(TenantTestCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.tenant_client = TenantClient(cls.tenant)

    def setUp(self):
        self.po_user = User.objects.create_user(username='po1', password='pass1234')
        self.po = ProductOwner.objects.create(
            user=self.po_user, owner_id='PO001', name='Test PO',
        )

    def test_list_all_products(self):
        Product.objects.create(product_id='P1', name='Product 1', version='1.0')
        response = self.tenant_client.get('/products/', **auth_header(self.po_user))
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_create_product(self):
        response = self.tenant_client.post(
            '/products/create/',
            data={'product_id': 'P1', 'name': 'Product 1', 'version': '1.0'},
            content_type='application/json',
            **auth_header(self.po_user),
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)


# ============================================================
# Defect listing + submit endpoints
# ============================================================


class DefectListingEndpointTest(TenantTestCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.tenant_client = TenantClient(cls.tenant)

    def setUp(self):
        self.po_user = User.objects.create_user(username='po1', password='pass1234')
        ProductOwner.objects.create(
            user=self.po_user, owner_id='PO001', name='Test PO',
        )
        self.tester_user = User.objects.create_user(username='tester1', password='pass1234')
        Tester.objects.create(user=self.tester_user, name='Test Tester')
        Product.objects.create(product_id='P1', name='Product 1', version='1.0')

    def test_list_all_defects(self):
        response = self.tenant_client.get('/defects/', **auth_header(self.po_user))
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_list_defects_by_status(self):
        response = self.tenant_client.get('/defects/NEW/', **auth_header(self.po_user))
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_submit_defect(self):
        response = self.tenant_client.post(
            '/defects/submit/',
            data={
                'product_id': 'P1',
                'version': '1.0',
                'title': 'Bug found',
                'description': 'Something broke',
                'steps': '1. Do this 2. See bug',
                'tester_email': 'tester@example.com',
            },
            content_type='application/json',
            **auth_header(self.tester_user),
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)


# ============================================================
# Defect lifecycle endpoints
# ============================================================

class DefectLifecycleEndpointTest(TenantTestCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.tenant_client = TenantClient(cls.tenant)

    def setUp(self):
        self.po_user = User.objects.create_user(username='po1', password='pass1234')
        self.po = ProductOwner.objects.create(
            user=self.po_user, owner_id='PO001', name='Test PO',
        )
        self.dev_user = User.objects.create_user(username='dev1', password='pass1234')
        self.dev = Developer.objects.create(
            user=self.dev_user, developer_id='D001', name='Test Dev',
        )
        self.product = Product.objects.create(
            product_id='P1', name='Product 1', version='1.0',
        )
        ProductOwnerAndProduct.objects.create(
            product_owner=self.po, product=self.product,
        )
        DeveloperAndProduct.objects.create(
            developer=self.dev, product=self.product,
        )

    def _make_defect(self, status_value='NEW', assigned_to='', fixed_by=None):
        return Defect.objects.create(
            product_id='P1',
            version='1.0',
            status=status_value,
            title='Bug',
            description='desc',
            steps='steps',
            assigned_to=assigned_to,
            fixed_by=fixed_by,
        )

    def test_accept_defect(self):
        defect = self._make_defect(status_value='NEW')
        response = self.tenant_client.patch(
            f'/defects/{defect.id}/accept/',
            data={'severity': 'MAJOR', 'priority': 'HIGH'},
            content_type='application/json',
            **auth_header(self.po_user),
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_reject_defect(self):
        defect = self._make_defect(status_value='NEW')
        response = self.tenant_client.patch(
            f'/defects/{defect.id}/reject/',
            data={'reason': 'Not a bug'},
            content_type='application/json',
            **auth_header(self.po_user),
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_duplicate_defect(self):
        parent = self._make_defect(status_value='OPEN')
        child = self._make_defect(status_value='NEW')
        response = self.tenant_client.patch(
            f'/defects/{child.id}/duplicate/',
            data={'parent_defect_id': parent.id},
            content_type='application/json',
            **auth_header(self.po_user),
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_assign_defect(self):
        defect = self._make_defect(status_value='OPEN')
        response = self.tenant_client.patch(
            f'/defects/{defect.id}/assign/',
            data={},
            content_type='application/json',
            **auth_header(self.dev_user),
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_fix_defect(self):
        defect = self._make_defect(
            status_value='ASSIGNED',
            assigned_to=self.dev.developer_id,
        )
        response = self.tenant_client.patch(
            f'/defects/{defect.id}/fix/',
            data={},
            content_type='application/json',
            **auth_header(self.dev_user),
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_resolve_defect(self):
        defect = self._make_defect(status_value='FIXED')
        response = self.tenant_client.patch(
            f'/defects/{defect.id}/resolve/',
            data={},
            content_type='application/json',
            **auth_header(self.po_user),
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_cannot_reproduce_defect(self):
        defect = self._make_defect(
            status_value='ASSIGNED',
            assigned_to=self.dev.developer_id,
        )
        response = self.tenant_client.patch(
            f'/defects/{defect.id}/cannot-reproduce/',
            data={},
            content_type='application/json',
            **auth_header(self.dev_user),
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_reopen_defect(self):
        defect = self._make_defect(status_value='FIXED', fixed_by=self.dev)
        response = self.tenant_client.patch(
            f'/defects/{defect.id}/reopen/',
            data={},
            content_type='application/json',
            **auth_header(self.po_user),
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_get_comments(self):
        defect = self._make_defect(status_value='OPEN')
        response = self.tenant_client.get(
            f'/defects/{defect.id}/comments/',
            **auth_header(self.po_user),
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_post_comment(self):
        defect = self._make_defect(status_value='OPEN')
        response = self.tenant_client.post(
            f'/defects/{defect.id}/comments/',
            data={'text': 'Looks broken to me'},
            content_type='application/json',
            **auth_header(self.po_user),
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)


# ============================================================
# Developer effectiveness endpoint
# ============================================================


class DeveloperEffectivenessEndpointTest(TenantTestCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.tenant_client = TenantClient(cls.tenant)

    def setUp(self):
        self.user = User.objects.create_user(username='dev1', password='pass1234')
        self.dev = Developer.objects.create(
            user=self.user, developer_id='D001', name='Test Dev',
        )

    def test_developer_effectiveness(self):
        response = self.tenant_client.get(
            f'/developers/{self.dev.developer_id}/effectiveness/',
            **auth_header(self.user),
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['classification'], 'Insufficient data')