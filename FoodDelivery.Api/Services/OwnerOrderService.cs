using FoodDelivery.Api.Contracts.Commerce;
using FoodDelivery.Api.Data;
using FoodDelivery.Api.Entities;
using Microsoft.EntityFrameworkCore;

namespace FoodDelivery.Api.Services;

public sealed class OwnerOrderService : IOwnerOrderService
{
    private readonly FoodDeliveryDbContext _db;

    public OwnerOrderService(FoodDeliveryDbContext db) => _db = db;

    public async Task<ServiceResult<IReadOnlyList<OwnerOrderDto>>> GetRestaurantOrdersAsync(
        int ownerId, string? status, CancellationToken ct)
    {
        var restaurantId = await _db.Restaurants
            .Where(x => x.OwnerId == ownerId)
            .Select(x => (int?)x.Id)
            .SingleOrDefaultAsync(ct);

        if (restaurantId is null)
            return ServiceResult<IReadOnlyList<OwnerOrderDto>>.Missing();

        var query = _db.Orders.AsNoTracking()
            .Where(x => x.Chef.RestaurantId == restaurantId.Value)
            .Include(x => x.Client)
            .Include(x => x.Chef)
            .Include(x => x.Products).ThenInclude(x => x.Product)
            .Include(x => x.Delivery).ThenInclude(x => x!.DeliveryMan)
            .AsQueryable();

        if (!string.IsNullOrWhiteSpace(status))
        {
            if (!Enum.TryParse<OrderStatus>(status, true, out var parsed))
                return ServiceResult<IReadOnlyList<OwnerOrderDto>>.Invalid("Unknown order status.");

            query = query.Where(x => x.Status == parsed);
        }

        var rows = await query.OrderByDescending(x => x.Date).Take(200).ToListAsync(ct);
        return ServiceResult<IReadOnlyList<OwnerOrderDto>>.Success(rows.Select(OwnerOrderDto.From).ToArray());
    }
}
