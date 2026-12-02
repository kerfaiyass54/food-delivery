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

    public async Task<ServiceResult<IReadOnlyList<DeliveryManSearchDto>>> SearchAsync(
        int ownerId, string? search, bool availableOnly, CancellationToken ct)
    {
        var ownsRestaurant = await _db.Restaurants.AnyAsync(x => x.OwnerId == ownerId, ct);
        if (!ownsRestaurant)
            return ServiceResult<IReadOnlyList<DeliveryManSearchDto>>.Missing();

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

        var rows = await query.OrderBy(x => x.Name).Take(50)
            .Select(man => new DeliveryManSearchDto(
                man.Id, man.Name, man.Speed, man.Price,
                man.Deliveries.Count(delivery => delivery.Status == DeliveryStatus.Pending)))
            .ToListAsync(ct);

        return ServiceResult<IReadOnlyList<DeliveryManSearchDto>>.Success(rows);
    }
}
