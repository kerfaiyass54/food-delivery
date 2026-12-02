using FoodDelivery.Api.Contracts.Commerce;
using FoodDelivery.Api.Data;
using FoodDelivery.Api.Entities;
using Microsoft.EntityFrameworkCore;

namespace FoodDelivery.Api.Services;

public sealed class OwnerDeliveryService : IOwnerDeliveryService
{
    private const int MaxActiveDeliveries = 5;
    private readonly FoodDeliveryDbContext _db;

    public OwnerDeliveryService(FoodDeliveryDbContext db) => _db = db;

    private Task<int?> GetRestaurantIdAsync(int ownerId, CancellationToken ct) =>
        _db.Restaurants.Where(x => x.OwnerId == ownerId)
            .Select(x => (int?)x.Id).SingleOrDefaultAsync(ct);

    public async Task<ServiceResult<IReadOnlyList<DeliveryDto>>> GetAllAsync(int ownerId, CancellationToken ct)
    {
        var restaurantId = await GetRestaurantIdAsync(ownerId, ct);
        if (restaurantId is null)
            return ServiceResult<IReadOnlyList<DeliveryDto>>.Missing();

        var rows = await _db.Deliveries.AsNoTracking()
            .Where(x => x.FoodOrder.Chef.RestaurantId == restaurantId.Value)
            .Include(x => x.DeliveryMan)
            .OrderByDescending(x => x.Date).Take(200).ToListAsync(ct);

        return ServiceResult<IReadOnlyList<DeliveryDto>>.Success(rows.Select(DeliveryDto.From).ToArray());
    }

    public async Task<ServiceResult<DeliveryDto>> CreateAsync(
        int ownerId, int foodOrderId, int deliveryManId, CancellationToken ct)
    {
        var restaurantId = await GetRestaurantIdAsync(ownerId, ct);
        if (restaurantId is null)
            return ServiceResult<DeliveryDto>.Missing();

        await using var transaction = await _db.Database.BeginTransactionAsync(ct);

        var order = await _db.Orders
            .FromSqlInterpolated($"SELECT * FROM \"Orders\" WHERE \"Id\" = {foodOrderId} FOR UPDATE")
            .Include(x => x.Chef)
            .Include(x => x.Delivery)
            .SingleOrDefaultAsync(ct);

        if (order is null || order.Chef.RestaurantId != restaurantId.Value)
            return ServiceResult<DeliveryDto>.Missing();

        if (order.Status == OrderStatus.Cancelled)
            return ServiceResult<DeliveryDto>.Conflicting("A cancelled order cannot receive a delivery.");

        if (order.Delivery is not null)
            return ServiceResult<DeliveryDto>.Conflicting("This order already has a delivery assigned.");

        var deliveryMan = await _db.DeliveryMen.SingleOrDefaultAsync(x => x.Id == deliveryManId, ct);
        if (deliveryMan is null)
            return ServiceResult<DeliveryDto>.Missing();

        var activeDeliveries = await _db.Deliveries.CountAsync(
            x => x.DeliveryManId == deliveryManId && x.Status == DeliveryStatus.Pending, ct);

        if (activeDeliveries >= MaxActiveDeliveries)
            return ServiceResult<DeliveryDto>.Conflicting("This deliveryman has reached the active-delivery limit.");

        var delivery = new Delivery
        {
            FoodOrderId = order.Id,
            FoodOrder = order,
            DeliveryManId = deliveryMan.Id,
            DeliveryMan = deliveryMan,
            Date = DateTimeOffset.UtcNow,
            Status = DeliveryStatus.Pending
        };

        _db.Deliveries.Add(delivery);
        try
        {
            await _db.SaveChangesAsync(ct);
            await transaction.CommitAsync(ct);
        }
        catch (DbUpdateException)
        {
            return ServiceResult<DeliveryDto>.Conflicting("A delivery may already have been assigned to this order.");
        }

        return ServiceResult<DeliveryDto>.Success(DeliveryDto.From(delivery));
    }

    public async Task<ServiceResult<DeliveryDto>> UpdateStatusAsync(
        int ownerId, int deliveryId, string status, CancellationToken ct)
    {
        if (!Enum.TryParse<DeliveryStatus>(status, true, out var nextStatus) ||
            !Enum.IsDefined(typeof(DeliveryStatus), nextStatus))
            return ServiceResult<DeliveryDto>.Invalid("Unknown delivery status.");

        var restaurantId = await GetRestaurantIdAsync(ownerId, ct);
        if (restaurantId is null)
            return ServiceResult<DeliveryDto>.Missing();

        var delivery = await _db.Deliveries
            .Include(x => x.DeliveryMan)
            .Include(x => x.FoodOrder).ThenInclude(x => x.Chef)
            .SingleOrDefaultAsync(x =>
                x.Id == deliveryId && x.FoodOrder.Chef.RestaurantId == restaurantId.Value, ct);

        if (delivery is null)
            return ServiceResult<DeliveryDto>.Missing();

        if (delivery.Status != DeliveryStatus.Pending)
            return ServiceResult<DeliveryDto>.Conflicting("A closed delivery cannot be changed.");

        if (nextStatus == DeliveryStatus.Pending)
            return ServiceResult<DeliveryDto>.Invalid("Choose Done, Broken, or Cancelled to close the delivery.");

        delivery.Status = nextStatus;
        await _db.SaveChangesAsync(ct);
        return ServiceResult<DeliveryDto>.Success(DeliveryDto.From(delivery));
    }
}
