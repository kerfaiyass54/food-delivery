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

    public async Task<ServiceResult<IReadOnlyList<DeliveryDto>>> GetAllAsync(int ownerId, CancellationToken ct)
    {
        if (!await _db.Restaurants.AnyAsync(x => x.OwnerId == ownerId, ct))
            return ServiceResult<IReadOnlyList<DeliveryDto>>.Missing();

        var deliveries = await _db.Deliveries
            .AsNoTracking()
            .Where(x => x.OwnerId == ownerId)
            .Include(x => x.DeliveryMan)
            .OrderByDescending(x => x.Date)
            .Take(200)
            .ToListAsync(ct);

        return ServiceResult<IReadOnlyList<DeliveryDto>>.Success(
            deliveries.Select(DeliveryDto.From).ToArray());
    }

    public async Task<ServiceResult<DeliveryDto>> CreateAsync(
        int ownerId,
        int deliveryManId,
        CancellationToken ct)
    {
        if (!await _db.Restaurants.AnyAsync(x => x.OwnerId == ownerId, ct))
            return ServiceResult<DeliveryDto>.Missing();

        await using var transaction = await _db.Database.BeginTransactionAsync(ct);

        var deliveryMan = await _db.DeliveryMen
            .SingleOrDefaultAsync(x => x.Id == deliveryManId, ct);

        if (deliveryMan is null)
            return ServiceResult<DeliveryDto>.Missing();

        if (!deliveryMan.IsAvailable)
            return ServiceResult<DeliveryDto>.Conflicting("This deliveryman is currently unavailable.");

        var activeDeliveries = await _db.Deliveries.CountAsync(
            x => x.DeliveryManId == deliveryManId && x.Status == DeliveryStatus.Pending,
            ct);

        if (activeDeliveries >= MaxActiveDeliveries)
            return ServiceResult<DeliveryDto>.Conflicting("This deliveryman has reached the active-delivery limit.");

        var delivery = new Delivery
        {
            OwnerId = ownerId,
            DeliveryManId = deliveryMan.Id,
            DeliveryMan = deliveryMan,
            Date = DateTimeOffset.UtcNow,
            Status = DeliveryStatus.Pending
        };

        _db.Deliveries.Add(delivery);
        await _db.SaveChangesAsync(ct);
        await transaction.CommitAsync(ct);

        return ServiceResult<DeliveryDto>.Success(DeliveryDto.From(delivery));
    }

    public async Task<ServiceResult<DeliveryDto>> UpdateStatusAsync(
        int ownerId,
        int deliveryId,
        string status,
        CancellationToken ct)
    {
        if (!Enum.TryParse<DeliveryStatus>(status, true, out var nextStatus) ||
            !Enum.IsDefined(typeof(DeliveryStatus), nextStatus))
            return ServiceResult<DeliveryDto>.Invalid("Unknown delivery status.");

        var delivery = await _db.Deliveries
            .Include(x => x.DeliveryMan)
            .SingleOrDefaultAsync(x => x.Id == deliveryId && x.OwnerId == ownerId, ct);

        if (delivery is null)
            return ServiceResult<DeliveryDto>.Missing();

        if (delivery.Status != DeliveryStatus.Pending)
            return ServiceResult<DeliveryDto>.Conflicting("A finished, broken, or cancelled delivery cannot be changed.");

        if (nextStatus == DeliveryStatus.Pending)
            return ServiceResult<DeliveryDto>.Invalid("Choose Done, Broken, or Cancelled to finish this delivery.");

        delivery.Status = nextStatus;
        await _db.SaveChangesAsync(ct);

        return ServiceResult<DeliveryDto>.Success(DeliveryDto.From(delivery));
    }
}
