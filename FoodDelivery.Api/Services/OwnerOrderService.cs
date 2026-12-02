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
        int ownerId,
        string? status,
        CancellationToken ct)
    {
        var restaurantId = await _db.Restaurants
            .Where(restaurant => restaurant.OwnerId == ownerId)
            .Select(restaurant => (int?)restaurant.Id)
            .SingleOrDefaultAsync(ct);

        if (restaurantId is null)
            return ServiceResult<IReadOnlyList<OwnerOrderDto>>.Missing();

        var query = _db.Orders
            .AsNoTracking()
            .Where(order => order.Products.Any(line =>
                line.Product.Chef.RestaurantId == restaurantId.Value))
            .Include(order => order.Client)
            .Include(order => order.Products)
            .ThenInclude(line => line.Product)
            .AsQueryable();

        if (!string.IsNullOrWhiteSpace(status))
        {
            if (!Enum.TryParse<OrderStatus>(status, true, out var parsed))
                return ServiceResult<IReadOnlyList<OwnerOrderDto>>.Invalid("Unknown order status.");

            query = query.Where(order => order.Status == parsed);
        }

        var rows = await query
            .OrderByDescending(order => order.Date)
            .Take(200)
            .ToListAsync(ct);

        return ServiceResult<IReadOnlyList<OwnerOrderDto>>.Success(
            rows.Select(OwnerOrderDto.From).ToArray());
    }
}
