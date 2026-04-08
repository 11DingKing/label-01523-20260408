"""
库房管理服务模块
"""
import logging
from decimal import Decimal
from django.db import transaction
from django.utils import timezone
from .models import Goods, StockIn, StockOut, Warning, Approval

logger = logging.getLogger('apps')


def check_and_create_warning(goods):
    """
    检查货物库存是否低于预警阈值，如果是则创建预警记录
    """
    if goods.quantity <= goods.warning_threshold:
        existing_warning = Warning.objects.filter(
            goods=goods,
            type='low_stock',
            is_read=False
        ).exists()
        
        if not existing_warning:
            Warning.objects.create(
                goods=goods,
                type='low_stock',
                message=f'货物 {goods.name}（{goods.code}）库存不足，当前库存: {goods.quantity}，预警阈值: {goods.warning_threshold}'
            )
            logger.info(f"创建库存预警: {goods.name}")


def check_and_clear_warning(goods):
    """
    检查货物库存是否高于预警阈值，如果是则清除未读的预警记录
    """
    if goods.quantity > goods.warning_threshold:
        Warning.objects.filter(
            goods=goods,
            type='low_stock',
            is_read=False
        ).update(is_read=True)
        logger.info(f"清除库存预警: {goods.name}")


def check_stock_warning(goods):
    """
    检查货物库存并处理预警（创建或清除）
    """
    check_and_create_warning(goods)
    check_and_clear_warning(goods)


@transaction.atomic
def create_stock_in(goods_id, quantity, operator, batch_no='', supplier='', remark=''):
    """
    创建入库记录并更新库存
    
    Args:
        goods_id: 货物ID
        quantity: 入库数量
        operator: 操作人
        batch_no: 批次号
        supplier: 供应商
        remark: 备注
    
    Returns:
        StockIn: 创建的入库记录
    """
    if quantity <= 0:
        raise ValueError('入库数量必须大于0')
    
    goods = Goods.objects.select_for_update().get(pk=goods_id)
    
    stock_in = StockIn.objects.create(
        goods=goods,
        operator=operator,
        quantity=quantity,
        batch_no=batch_no,
        supplier=supplier,
        remark=remark
    )
    
    goods.quantity += Decimal(str(quantity))
    goods.save()
    
    check_stock_warning(goods)
    
    logger.info(f"User {operator.username} created stock in: {goods.name} +{quantity}")
    
    return stock_in


@transaction.atomic
def create_stock_out_request(goods_id, quantity, operator, receiver, receiver_dept='', remark=''):
    """
    创建出库申请
    
    Args:
        goods_id: 货物ID
        quantity: 出库数量
        operator: 操作人
        receiver: 领用人
        receiver_dept: 领用部门
        remark: 备注
    
    Returns:
        tuple: (StockOut, Approval) 出库记录和审批记录
    """
    if quantity <= 0:
        raise ValueError('出库数量必须大于0')
    
    goods = Goods.objects.get(pk=goods_id)
    
    if goods.quantity < quantity:
        raise ValueError('库存不足')
    
    stock_out = StockOut.objects.create(
        goods=goods,
        operator=operator,
        receiver=receiver,
        receiver_dept=receiver_dept,
        quantity=quantity,
        status='pending',
        remark=remark
    )
    
    approval = Approval.objects.create(
        stock_out=stock_out
    )
    
    logger.info(f"User {operator.username} created stock out request: {goods.name} -{quantity}")
    
    return stock_out, approval


@transaction.atomic
def approve_stock_out(approval_id, approver, remark=''):
    """
    审批通过出库申请
    
    Args:
        approval_id: 审批记录ID
        approver: 审批人
        remark: 审批意见
    
    Returns:
        Approval: 更新后的审批记录
    """
    approval = Approval.objects.select_for_update().get(pk=approval_id)
    
    if approval.status != 'pending':
        raise ValueError('该审批已处理')
    
    stock_out = approval.stock_out
    goods = stock_out.goods
    
    if goods.quantity < stock_out.quantity:
        raise ValueError('库存不足')
    
    approval.status = 'approved'
    approval.approver = approver
    approval.remark = remark
    approval.save()
    
    stock_out.status = 'approved'
    stock_out.stock_out_time = timezone.now()
    stock_out.save()
    
    goods.quantity -= Decimal(str(stock_out.quantity))
    goods.save()
    
    check_stock_warning(goods)
    
    logger.info(f"User {approver.username} approved stock out: {goods.name} -{stock_out.quantity}")
    
    return approval


@transaction.atomic
def reject_stock_out(approval_id, approver, remark=''):
    """
    审批拒绝出库申请
    
    Args:
        approval_id: 审批记录ID
        approver: 审批人
        remark: 审批意见
    
    Returns:
        Approval: 更新后的审批记录
    """
    approval = Approval.objects.select_for_update().get(pk=approval_id)
    
    if approval.status != 'pending':
        raise ValueError('该审批已处理')
    
    stock_out = approval.stock_out
    
    approval.status = 'rejected'
    approval.approver = approver
    approval.remark = remark
    approval.save()
    
    stock_out.status = 'rejected'
    stock_out.save()
    
    logger.info(f"User {approver.username} rejected stock out: {stock_out.goods.name}")
    
    return approval
