"""
库房管理模块测试用例
"""
from decimal import Decimal
from django.test import TestCase
from rest_framework.test import APITestCase, APIClient
from rest_framework import status
from apps.authentication.models import User
from apps.authentication.backends import generate_token
from .models import Unit, Category, Variety, Goods, StockIn, StockOut, Warning, Approval


class UnitModelTest(TestCase):
    """单位模型测试"""
    
    def test_create_unit(self):
        """测试创建单位"""
        unit = Unit.objects.create(
            name='千克'
        )
        
        self.assertEqual(unit.name, '千克')
        self.assertTrue(unit.is_active)
    
    def test_unit_str(self):
        """测试单位字符串表示"""
        unit = Unit.objects.create(name='米')
        self.assertEqual(str(unit), '米')


class CategoryModelTest(TestCase):
    """品类模型测试"""
    
    def setUp(self):
        """测试前准备"""
        self.unit = Unit.objects.create(name='支')
    
    def test_create_category(self):
        """测试创建品类"""
        category = Category.objects.create(
            name='办公用品',
            unit=self.unit
        )
        
        self.assertEqual(category.name, '办公用品')
        self.assertEqual(category.unit, self.unit)
    
    def test_category_str(self):
        """测试品类字符串表示"""
        category = Category.objects.create(
            name='电子设备',
            unit=self.unit
        )
        self.assertEqual(str(category), '电子设备')


class VarietyModelTest(TestCase):
    """品种模型测试"""
    
    def setUp(self):
        """测试前准备"""
        self.unit = Unit.objects.create(name='支')
        self.category = Category.objects.create(name='办公用品', unit=self.unit)
    
    def test_create_variety(self):
        """测试创建品种"""
        variety = Variety.objects.create(
            category=self.category,
            name='笔类'
        )
        
        self.assertEqual(variety.category, self.category)
        self.assertEqual(variety.name, '笔类')
    
    def test_variety_str(self):
        """测试品种字符串表示"""
        variety = Variety.objects.create(
            category=self.category,
            name='纸类'
        )
        self.assertIn('办公用品', str(variety))
        self.assertIn('纸类', str(variety))


class GoodsModelTest(TestCase):
    """货物模型测试"""
    
    def setUp(self):
        """测试前准备"""
        self.unit = Unit.objects.create(name='支')
        self.category = Category.objects.create(name='办公用品', unit=self.unit)
        self.variety = Variety.objects.create(
            category=self.category,
            name='笔类'
        )
    
    def test_create_goods(self):
        """测试创建货物"""
        goods = Goods.objects.create(
            variety=self.variety,
            name='圆珠笔',
            code='YZB001',
            quantity=100,
            warning_threshold=10
        )
        
        self.assertEqual(goods.name, '圆珠笔')
        self.assertEqual(goods.quantity, 100)
        self.assertFalse(goods.is_warning)
    
    def test_goods_warning(self):
        """测试货物预警"""
        goods = Goods.objects.create(
            variety=self.variety,
            name='铅笔',
            code='QB001',
            quantity=5,
            warning_threshold=10
        )
        
        self.assertTrue(goods.is_warning)
    
    def test_goods_str(self):
        """测试货物字符串表示"""
        goods = Goods.objects.create(
            variety=self.variety,
            name='钢笔',
            code='GB001'
        )
        self.assertEqual(str(goods), '钢笔')


class UnitAPITest(APITestCase):
    """单位API测试"""
    
    def setUp(self):
        """测试前准备"""
        self.client = APIClient()
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123'
        )
        self.token = generate_token(self.user)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.token}')
        self.url = '/api/units/'
    
    def test_list_units(self):
        """测试获取单位列表"""
        Unit.objects.create(name='千克')
        Unit.objects.create(name='米')
        
        response = self.client.get(self.url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.json()
        self.assertTrue(data['success'])
        self.assertEqual(len(data['data']['list']), 2)
    
    def test_create_unit(self):
        """测试创建单位"""
        response = self.client.post(self.url, {
            'name': '升'
        }, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.json()
        self.assertTrue(data['success'])
        self.assertEqual(data['data']['name'], '升')
    
    def test_create_duplicate_unit(self):
        """测试创建重复单位"""
        Unit.objects.create(name='千克')
        
        response = self.client.post(self.url, {
            'name': '千克'
        }, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    
    def test_delete_unit(self):
        """测试删除单位"""
        unit = Unit.objects.create(name='临时单位')
        
        response = self.client.delete(f'{self.url}{unit.id}/')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(Unit.objects.filter(id=unit.id).exists())


class CategoryAPITest(APITestCase):
    """品类API测试"""
    
    def setUp(self):
        """测试前准备"""
        self.client = APIClient()
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123'
        )
        self.token = generate_token(self.user)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.token}')
        self.unit = Unit.objects.create(name='支')
        self.url = '/api/categories/'
    
    def test_list_categories(self):
        """测试获取品类列表"""
        Category.objects.create(name='办公用品', unit=self.unit)
        Category.objects.create(name='电子设备', unit=self.unit)
        
        response = self.client.get(self.url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.json()
        self.assertTrue(data['success'])
        self.assertEqual(len(data['data']['list']), 2)
    
    def test_create_category(self):
        """测试创建品类"""
        response = self.client.post(self.url, {
            'name': '劳保用品',
            'unit': self.unit.id
        }, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.json()
        self.assertTrue(data['success'])


class GoodsAPITest(APITestCase):
    """货物API测试"""
    
    def setUp(self):
        """测试前准备"""
        self.client = APIClient()
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123'
        )
        self.token = generate_token(self.user)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.token}')
        
        self.unit = Unit.objects.create(name='支')
        self.category = Category.objects.create(name='办公用品', unit=self.unit)
        self.variety = Variety.objects.create(
            category=self.category,
            name='笔类'
        )
        self.url = '/api/goods/'
    
    def test_list_goods(self):
        """测试获取货物列表"""
        Goods.objects.create(
            variety=self.variety,
            name='圆珠笔',
            code='YZB001'
        )
        
        response = self.client.get(self.url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.json()
        self.assertTrue(data['success'])
        self.assertIn('list', data['data'])
    
    def test_create_goods(self):
        """测试创建货物"""
        response = self.client.post(self.url, {
            'variety': self.variety.id,
            'name': '钢笔',
            'code': 'GB001',
            'warning_threshold': 10
        }, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.json()
        self.assertTrue(data['success'])


class StockInAPITest(APITestCase):
    """入库API测试"""
    
    def setUp(self):
        """测试前准备"""
        self.client = APIClient()
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123'
        )
        self.token = generate_token(self.user)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.token}')
        
        self.unit = Unit.objects.create(name='支')
        self.category = Category.objects.create(name='办公用品', unit=self.unit)
        self.variety = Variety.objects.create(
            category=self.category,
            name='笔类'
        )
        self.goods = Goods.objects.create(
            variety=self.variety,
            name='圆珠笔',
            code='YZB001',
            quantity=0
        )
        self.url = '/api/stock-in/'
    
    def test_stock_in(self):
        """测试入库"""
        response = self.client.post(self.url, {
            'goods': self.goods.id,
            'quantity': 100,
            'batch_no': 'BATCH001',
            'supplier': '供应商A'
        }, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # 验证库存更新
        self.goods.refresh_from_db()
        self.assertEqual(self.goods.quantity, 100)
    
    def test_stock_in_invalid_quantity(self):
        """测试入库数量无效"""
        response = self.client.post(self.url, {
            'goods': self.goods.id,
            'quantity': -10
        }, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class StockOutAPITest(APITestCase):
    """出库API测试"""
    
    def setUp(self):
        """测试前准备"""
        self.client = APIClient()
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123'
        )
        self.token = generate_token(self.user)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.token}')
        
        self.unit = Unit.objects.create(name='支')
        self.category = Category.objects.create(name='办公用品', unit=self.unit)
        self.variety = Variety.objects.create(
            category=self.category,
            name='笔类'
        )
        self.goods = Goods.objects.create(
            variety=self.variety,
            name='圆珠笔',
            code='YZB001',
            quantity=100
        )
        self.url = '/api/stock-out/'
    
    def test_stock_out_request(self):
        """测试出库申请"""
        response = self.client.post(self.url, {
            'goods': self.goods.id,
            'quantity': 10,
            'receiver': '张三',
            'receiver_dept': '办公室'
        }, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.json()
        self.assertEqual(data['data']['status'], 'pending')
    
    def test_stock_out_exceed_quantity(self):
        """测试出库数量超过库存"""
        response = self.client.post(self.url, {
            'goods': self.goods.id,
            'quantity': 200,
            'receiver': '张三'
        }, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class ApprovalAPITest(APITestCase):
    """审批API测试"""
    
    def setUp(self):
        """测试前准备"""
        self.client = APIClient()
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123'
        )
        self.token = generate_token(self.user)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.token}')
        
        self.unit = Unit.objects.create(name='支')
        self.category = Category.objects.create(name='办公用品', unit=self.unit)
        self.variety = Variety.objects.create(
            category=self.category,
            name='笔类'
        )
        self.goods = Goods.objects.create(
            variety=self.variety,
            name='圆珠笔',
            code='YZB001',
            quantity=100
        )
        
        # 创建出库申请
        self.stock_out = StockOut.objects.create(
            goods=self.goods,
            operator=self.user,
            receiver='张三',
            quantity=10,
            status='pending'
        )
        self.approval = Approval.objects.create(
            stock_out=self.stock_out
        )
    
    def test_approve(self):
        """测试审批通过"""
        response = self.client.put(f'/api/approvals/{self.approval.id}/', {
            'action': 'approve',
            'remark': '同意'
        }, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # 验证状态更新
        self.approval.refresh_from_db()
        self.assertEqual(self.approval.status, 'approved')
        
        # 验证库存扣减
        self.goods.refresh_from_db()
        self.assertEqual(self.goods.quantity, 90)
    
    def test_reject(self):
        """测试审批拒绝"""
        response = self.client.put(f'/api/approvals/{self.approval.id}/', {
            'action': 'reject',
            'remark': '库存不足'
        }, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # 验证状态更新
        self.approval.refresh_from_db()
        self.assertEqual(self.approval.status, 'rejected')
        
        # 验证库存未变
        self.goods.refresh_from_db()
        self.assertEqual(self.goods.quantity, 100)


class WarningTest(TestCase):
    """预警测试"""
    
    def setUp(self):
        """测试前准备"""
        self.unit = Unit.objects.create(name='支')
        self.category = Category.objects.create(name='办公用品', unit=self.unit)
        self.variety = Variety.objects.create(
            category=self.category,
            name='笔类'
        )
    
    def test_low_stock_warning_created(self):
        """测试库存不足时创建预警"""
        from .services import check_stock_warning
        
        goods = Goods.objects.create(
            variety=self.variety,
            name='圆珠笔',
            code='YZB001',
            quantity=5,
            warning_threshold=10
        )
        
        check_stock_warning(goods)
        
        warning = Warning.objects.filter(goods=goods, type='low_stock').first()
        self.assertIsNotNone(warning)
        self.assertFalse(warning.is_read)
    
    def test_warning_cleared_when_stock_sufficient(self):
        """测试库存充足时清除预警"""
        from .services import check_stock_warning, check_and_clear_warning
        
        goods = Goods.objects.create(
            variety=self.variety,
            name='圆珠笔',
            code='YZB001',
            quantity=5,
            warning_threshold=10
        )
        
        # 创建预警
        Warning.objects.create(
            goods=goods,
            type='low_stock',
            message='库存不足',
            is_read=False
        )
        
        # 库存增加
        goods.quantity = 20
        goods.save()
        
        # 检查预警
        check_and_clear_warning(goods)
        
        warning = Warning.objects.filter(goods=goods, type='low_stock').first()
        self.assertTrue(warning.is_read)
