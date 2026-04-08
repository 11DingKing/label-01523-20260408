"""
测试服务函数
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'warehouse_system.settings')
django.setup()

from decimal import Decimal
from django.test import TestCase
from django.contrib.auth import get_user_model
from apps.warehouse.models import Unit, Category, Variety, Goods, StockIn, StockOut, Warning, Approval
from apps.warehouse.services import (
    create_stock_in,
    create_stock_out_request,
    approve_stock_out,
    reject_stock_out,
    check_stock_warning,
    check_and_create_warning,
    check_and_clear_warning
)

User = get_user_model()


def test_services():
    """测试所有服务函数"""
    print("=" * 60)
    print("测试库房管理服务函数")
    print("=" * 60)
    
    # 清理测试数据
    Warning.objects.all().delete()
    Approval.objects.all().delete()
    StockOut.objects.all().delete()
    StockIn.objects.all().delete()
    Goods.objects.all().delete()
    Variety.objects.all().delete()
    Category.objects.all().delete()
    Unit.objects.all().delete()
    User.objects.filter(username='testuser').delete()
    
    # 创建测试用户
    user = User.objects.create_user(
        username='testuser',
        password='testpass123'
    )
    print(f"\n✓ 创建测试用户: {user.username}")
    
    # 创建单位
    unit = Unit.objects.create(name='支')
    print(f"✓ 创建单位: {unit.name}")
    
    # 创建品类
    category = Category.objects.create(name='办公用品', unit=unit)
    print(f"✓ 创建品类: {category.name}")
    
    # 创建品种
    variety = Variety.objects.create(name='笔类', category=category)
    print(f"✓ 创建品种: {variety.name}")
    
    # 创建货物
    goods = Goods.objects.create(
        variety=variety,
        name='圆珠笔',
        code='YZB001',
        quantity=100,
        warning_threshold=10
    )
    print(f"\n✓ 创建货物: {goods.name}, 初始库存: {goods.quantity}")
    
    # 测试 1: 入库操作
    print("\n" + "-" * 40)
    print("测试 1: 入库操作")
    print("-" * 40)
    
    initial_quantity = goods.quantity
    stock_in_quantity = 50
    
    stock_in = create_stock_in(
        goods_id=goods.id,
        quantity=stock_in_quantity,
        operator=user,
        batch_no='BATCH001',
        supplier='供应商A'
    )
    
    goods.refresh_from_db()
    expected_quantity = initial_quantity + stock_in_quantity
    
    print(f"  入库数量: {stock_in_quantity}")
    print(f"  入库后库存: {goods.quantity}")
    print(f"  预期库存: {expected_quantity}")
    
    assert goods.quantity == expected_quantity, f"入库后库存不正确: 预期 {expected_quantity}, 实际 {goods.quantity}"
    print("  ✓ 入库操作测试通过!")
    
    # 测试 2: 出库申请
    print("\n" + "-" * 40)
    print("测试 2: 出库申请")
    print("-" * 40)
    
    stock_out_quantity = 30
    
    stock_out, approval = create_stock_out_request(
        goods_id=goods.id,
        quantity=stock_out_quantity,
        operator=user,
        receiver='张三',
        receiver_dept='办公室'
    )
    
    goods.refresh_from_db()
    
    print(f"  出库申请数量: {stock_out_quantity}")
    print(f"  出库申请状态: {stock_out.status}")
    print(f"  审批状态: {approval.status}")
    print(f"  申请后库存: {goods.quantity} (未变化)")
    
    assert stock_out.status == 'pending', f"出库申请状态不正确: 预期 pending, 实际 {stock_out.status}"
    assert approval.status == 'pending', f"审批状态不正确: 预期 pending, 实际 {approval.status}"
    assert goods.quantity == expected_quantity, f"申请后库存不应变化: 预期 {expected_quantity}, 实际 {goods.quantity}"
    print("  ✓ 出库申请测试通过!")
    
    # 测试 3: 审批通过
    print("\n" + "-" * 40)
    print("测试 3: 审批通过")
    print("-" * 40)
    
    approval = approve_stock_out(
        approval_id=approval.id,
        approver=user,
        remark='同意'
    )
    
    stock_out.refresh_from_db()
    goods.refresh_from_db()
    
    expected_after_approve = expected_quantity - stock_out_quantity
    
    print(f"  审批后状态: {approval.status}")
    print(f"  出库状态: {stock_out.status}")
    print(f"  审批后库存: {goods.quantity}")
    print(f"  预期库存: {expected_after_approve}")
    
    assert approval.status == 'approved', f"审批状态不正确: 预期 approved, 实际 {approval.status}"
    assert stock_out.status == 'approved', f"出库状态不正确: 预期 approved, 实际 {stock_out.status}"
    assert goods.quantity == expected_after_approve, f"审批后库存不正确: 预期 {expected_after_approve}, 实际 {goods.quantity}"
    print("  ✓ 审批通过测试通过!")
    
    # 测试 4: 审批拒绝
    print("\n" + "-" * 40)
    print("测试 4: 审批拒绝")
    print("-" * 40)
    
    # 创建新的出库申请
    stock_out2, approval2 = create_stock_out_request(
        goods_id=goods.id,
        quantity=10,
        operator=user,
        receiver='李四'
    )
    
    quantity_before_reject = goods.quantity
    
    approval2 = reject_stock_out(
        approval_id=approval2.id,
        approver=user,
        remark='库存不足'
    )
    
    stock_out2.refresh_from_db()
    goods.refresh_from_db()
    
    print(f"  拒绝前库存: {quantity_before_reject}")
    print(f"  拒绝后状态: {approval2.status}")
    print(f"  出库状态: {stock_out2.status}")
    print(f"  拒绝后库存: {goods.quantity} (未变化)")
    
    assert approval2.status == 'rejected', f"审批状态不正确: 预期 rejected, 实际 {approval2.status}"
    assert stock_out2.status == 'rejected', f"出库状态不正确: 预期 rejected, 实际 {stock_out2.status}"
    assert goods.quantity == quantity_before_reject, f"拒绝后库存不应变化: 预期 {quantity_before_reject}, 实际 {goods.quantity}"
    print("  ✓ 审批拒绝测试通过!")
    
    # 测试 5: 库存不足预警
    print("\n" + "-" * 40)
    print("测试 5: 库存不足预警")
    print("-" * 40)
    
    # 创建一个库存低于预警阈值的货物
    goods_low = Goods.objects.create(
        variety=variety,
        name='铅笔',
        code='QB001',
        quantity=5,
        warning_threshold=10
    )
    
    print(f"  货物: {goods_low.name}")
    print(f"  当前库存: {goods_low.quantity}")
    print(f"  预警阈值: {goods_low.warning_threshold}")
    print(f"  是否预警: {goods_low.is_warning}")
    
    # 检查预警
    check_stock_warning(goods_low)
    
    warning = Warning.objects.filter(goods=goods_low, type='low_stock').first()
    
    assert warning is not None, "应该创建预警记录"
    assert warning.is_read == False, "预警应该是未读状态"
    print(f"  ✓ 预警已创建: {warning.message}")
    
    # 测试 6: 库存充足时清除预警
    print("\n" + "-" * 40)
    print("测试 6: 库存充足时清除预警")
    print("-" * 40)
    
    # 入库增加库存
    create_stock_in(
        goods_id=goods_low.id,
        quantity=20,
        operator=user
    )
    
    goods_low.refresh_from_db()
    print(f"  入库后库存: {goods_low.quantity}")
    print(f"  预警阈值: {goods_low.warning_threshold}")
    print(f"  是否预警: {goods_low.is_warning}")
    
    # 检查预警
    check_stock_warning(goods_low)
    
    warning.refresh_from_db()
    
    assert warning.is_read == True, "预警应该被标记为已读"
    print(f"  ✓ 预警已标记为已读")
    
    # 测试 7: 入库数量无效
    print("\n" + "-" * 40)
    print("测试 7: 入库数量无效")
    print("-" * 40)
    
    try:
        create_stock_in(
            goods_id=goods.id,
            quantity=-10,
            operator=user
        )
        assert False, "应该抛出异常"
    except ValueError as e:
        print(f"  ✓ 正确抛出异常: {e}")
    
    # 测试 8: 出库数量超过库存
    print("\n" + "-" * 40)
    print("测试 8: 出库数量超过库存")
    print("-" * 40)
    
    try:
        create_stock_out_request(
            goods_id=goods.id,
            quantity=1000,
            operator=user,
            receiver='王五'
        )
        assert False, "应该抛出异常"
    except ValueError as e:
        print(f"  ✓ 正确抛出异常: {e}")
    
    # 测试 9: 重复审批
    print("\n" + "-" * 40)
    print("测试 9: 重复审批")
    print("-" * 40)
    
    try:
        approve_stock_out(
            approval_id=approval.id,
            approver=user
        )
        assert False, "应该抛出异常"
    except ValueError as e:
        print(f"  ✓ 正确抛出异常: {e}")
    
    print("\n" + "=" * 60)
    print("所有测试通过!")
    print("=" * 60)
    
    # 清理测试数据
    Warning.objects.all().delete()
    Approval.objects.all().delete()
    StockOut.objects.all().delete()
    StockIn.objects.all().delete()
    Goods.objects.all().delete()
    Variety.objects.all().delete()
    Category.objects.all().delete()
    Unit.objects.all().delete()
    User.objects.filter(username='testuser').delete()


if __name__ == '__main__':
    test_services()
