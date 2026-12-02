using FoodDelivery.Api.Contracts.Commerce;
using FoodDelivery.Api.Data;
using FoodDelivery.Api.Entities;
using Microsoft.EntityFrameworkCore;
namespace FoodDelivery.Api.Services;
public sealed class OwnerOrderService : IOwnerOrderService
{
 private readonly FoodDeliveryDbContext _db;
 public OwnerOrderService(FoodDeliveryDbContext db)=>_db=db;
 public async Task<ServiceResult<IReadOnlyList<OwnerOrderDto>>> GetRestaurantOrdersAsync(int ownerId,string? status,CancellationToken ct)
 {
  if(!await _db.Restaurants.AnyAsync(r=>r.OwnerId==ownerId,ct)) return ServiceResult<IReadOnlyList<OwnerOrderDto>>.Missing();
  var q=_db.Orders.AsNoTracking().Where(o=>_db.Restaurants.Any(r=>r.OwnerId==ownerId && r.Chefs.Any(c=>c.Id==o.ChefId)))
   .Include(o=>o.Client).Include(o=>o.Chef).Include(o=>o.Products).ThenInclude(p=>p.Product)
   .Include(o=>o.Delivery).ThenInclude(d=>d!.DeliveryMan).AsQueryable();
  if(!string.IsNullOrWhiteSpace(status)){if(!Enum.TryParse<OrderStatus>(status,true,out var parsed))return ServiceResult<IReadOnlyList<OwnerOrderDto>>.Invalid("Unknown order status.");q=q.Where(o=>o.Status==parsed);}
  var rows=await q.OrderByDescending(o=>o.Date).Take(200).ToListAsync(ct);
  return ServiceResult<IReadOnlyList<OwnerOrderDto>>.Success(rows.Select(OwnerOrderDto.From).ToArray());
 }
}
