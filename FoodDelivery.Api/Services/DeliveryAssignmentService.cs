using FoodDelivery.Api.Contracts.Commerce;
using FoodDelivery.Api.Data;
using FoodDelivery.Api.Entities;
using Microsoft.EntityFrameworkCore;
namespace FoodDelivery.Api.Services;
public sealed class DeliveryAssignmentService(FoodDeliveryDbContext db) : IDeliveryAssignmentService
{
 public async Task<ServiceResult<OwnerOrderDto>> AssignAsync(int ownerId,int orderId,int deliveryManId,CancellationToken ct)
 {
  await using var tx=await db.Database.BeginTransactionAsync(ct);
  var order=await db.Orders.Where(o=>o.Id==orderId && db.Restaurants.Any(r=>r.OwnerId==ownerId && r.Chefs.Any(c=>c.Id==o.ChefId)))
   .Include(o=>o.Client).Include(o=>o.Chef).Include(o=>o.Products).ThenInclude(p=>p.Product)
   .Include(o=>o.Delivery).ThenInclude(d=>d!.DeliveryMan).SingleOrDefaultAsync(ct);
  if(order is null)return ServiceResult<OwnerOrderDto>.Missing();
  if(order.Status==OrderStatus.Cancelled)return ServiceResult<OwnerOrderDto>.Conflicting("Cancelled orders cannot be assigned.");
  if(order.Delivery is not null)return ServiceResult<OwnerOrderDto>.Conflicting("This order already has a delivery.");
  var man=await db.DeliveryMen.SingleOrDefaultAsync(x=>x.Id==deliveryManId,ct);
  if(man is null)return ServiceResult<OwnerOrderDto>.Missing();
  if(!man.IsAvailable)return ServiceResult<OwnerOrderDto>.Conflicting("Delivery man is unavailable.");
  var active=await db.Deliveries.CountAsync(x=>x.DeliveryManId==deliveryManId && x.Status==DeliveryStatus.Pending,ct);
  if(active>=5)return ServiceResult<OwnerOrderDto>.Conflicting("Delivery man reached the active-delivery limit.");
  order.Delivery=new Delivery{Date=DateTimeOffset.UtcNow,Status=DeliveryStatus.Pending,DeliveryManId=man.Id,DeliveryMan=man};
  await db.SaveChangesAsync(ct); await tx.CommitAsync(ct);
  return ServiceResult<OwnerOrderDto>.Success(OwnerOrderDto.From(order));
 }
}
