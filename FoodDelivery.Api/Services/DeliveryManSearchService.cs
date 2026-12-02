using FoodDelivery.Api.Contracts.Commerce;
using FoodDelivery.Api.Data;
using FoodDelivery.Api.Entities;
using Microsoft.EntityFrameworkCore;
namespace FoodDelivery.Api.Services;
public sealed class DeliveryManSearchService : IDeliveryManSearchService
{
 private readonly FoodDeliveryDbContext _db;
 public DeliveryManSearchService(FoodDeliveryDbContext db) => _db=db;
 public async Task<ServiceResult<IReadOnlyList<DeliveryManSearchDto>>> SearchAsync(string? search,bool availableOnly,CancellationToken ct)
 {
  var q=_db.DeliveryMen.AsNoTracking().AsQueryable();
  if(availableOnly) q=q.Where(x=>x.IsAvailable);
  if(!string.IsNullOrWhiteSpace(search)){var term=search.Trim();q=q.Where(x=>EF.Functions.ILike(x.Name,"%"+term+"%"));}
  var rows=await q.OrderBy(x=>x.Name).Take(50).Select(x=>new DeliveryManSearchDto(x.Id,x.Name,x.Speed,x.Price,x.IsAvailable,x.Deliveries.Count(d=>d.Status==DeliveryStatus.Pending))).ToListAsync(ct);
  return ServiceResult<IReadOnlyList<DeliveryManSearchDto>>.Success(rows);
 }
}
