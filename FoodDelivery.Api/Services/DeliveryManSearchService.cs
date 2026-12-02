using FoodDelivery.Api.Contracts.Commerce;
using FoodDelivery.Api.Data;
using FoodDelivery.Api.Entities;
using Microsoft.EntityFrameworkCore;

namespace FoodDelivery.Api.Services;

public sealed class DeliveryManSearchService : IDeliveryManSearchService
{
    private const int MaxActiveDeliveries = 5;
    private readonly FoodDeliveryDbContext _db;

    public DeliveryManSearchService(FoodDeliveryDbContext db) => _db = db;

    public async Task<ServiceResult<IReadOnlyList<DeliveryManDto>>> SearchAsync(
        int ownerId, string? search, bool availableOnly, CancellationToken ct)
    {
        if (!await _db.Restaurants.AnyAsync(x => x.OwnerId == ownerId, ct))
            return ServiceResult<IReadOnlyList<DeliveryManDto>>.Missing();

        var query = _db.DeliveryMen.AsNoTracking().AsQueryable();

        if (!string.IsNullOrWhiteSpace(search))
        {
            var term = search.Trim();
            query = query.Where(x => EF.Functions.ILike(x.Name, "%" + term + "%"));
        }

        if (availableOnly)
        {
            query = query.Where(man =>
                man.Deliveries.Count(delivery => delivery.Status == DeliveryStatus.Pending) < MaxActiveDeliveries);
        }

        var rows = await query.OrderBy(x => x.Name).Take(50).ToListAsync(ct);
        return ServiceResult<IReadOnlyList<DeliveryManDto>>.Success(rows.Select(DeliveryManDto.From).ToArray());
    }
}
