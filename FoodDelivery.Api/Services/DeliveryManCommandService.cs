using FoodDelivery.Api.Contracts.Commerce;
using FoodDelivery.Api.Data;
using FoodDelivery.Api.Entities;
using Microsoft.EntityFrameworkCore;

namespace FoodDelivery.Api.Services;

public sealed class DeliveryManCommandService : IDeliveryManCommandService
{
    private readonly FoodDeliveryDbContext _db;

    public DeliveryManCommandService(FoodDeliveryDbContext db) => _db = db;

    public async Task<ServiceResult<IReadOnlyList<DeliveryManCommandDto>>> GetAssignedCommandsAsync(
        int deliveryManId, CancellationToken ct)
    {
        if (!await _db.DeliveryMen.AnyAsync(x => x.Id == deliveryManId, ct))
            return ServiceResult<IReadOnlyList<DeliveryManCommandDto>>.Missing();

        var deliveries = await _db.Deliveries
            .AsNoTracking()
            .Where(x => x.DeliveryManId == deliveryManId)
            .Include(x => x.DeliveryMan)
            .Include(x => x.FoodOrder)
                .ThenInclude(x => x.Products)
                    .ThenInclude(x => x.Product)
            .OrderByDescending(x => x.Date)
            .Take(100)
            .ToListAsync(ct);

        var commands = deliveries
            .Select(delivery => new DeliveryManCommandDto(
                DeliveryDto.From(delivery),
                OrderDto.From(delivery.FoodOrder)))
            .ToArray();

        return ServiceResult<IReadOnlyList<DeliveryManCommandDto>>.Success(commands);
    }

    public async Task<ServiceResult<DeliveryDto>> SetDeliveryPriceAsync(
        int deliveryManId, int deliveryId, decimal price, CancellationToken ct)
    {
        if (price <= 0 || price > 9999999999999999.99m)
            return ServiceResult<DeliveryDto>.Invalid("The delivery price must be greater than zero.");

        await using var transaction = await _db.Database.BeginTransactionAsync(ct);
        var delivery = await _db.Deliveries
            .FromSqlInterpolated($"""
                SELECT * FROM "Deliveries"
                WHERE "Id" = {deliveryId} AND "DeliveryManId" = {deliveryManId}
                FOR UPDATE
                """)
            .SingleOrDefaultAsync(ct);

        if (delivery is null)
            return ServiceResult<DeliveryDto>.Missing();

        if (delivery.Status != DeliveryStatus.Pending)
            return ServiceResult<DeliveryDto>.Conflicting("The delivery price can only be set while the delivery is pending.");

        delivery.Price = decimal.Round(price, 2, MidpointRounding.AwayFromZero);
        await _db.SaveChangesAsync(ct);
        await transaction.CommitAsync(ct);

        var updated = await _db.Deliveries.AsNoTracking()
            .Include(x => x.DeliveryMan)
            .SingleAsync(x => x.Id == deliveryId, ct);

        return ServiceResult<DeliveryDto>.Success(DeliveryDto.From(updated));
    }

    public async Task<ServiceResult<DeliveryDto>> UpdateDeliveryStatusAsync(
        int deliveryManId, int deliveryId, DeliveryStatus status, CancellationToken ct)
    {
        if (!Enum.IsDefined(typeof(DeliveryStatus), status) || status == DeliveryStatus.Pending)
            return ServiceResult<DeliveryDto>.Invalid("Choose Done, Broken, or Cancelled.");

        await using var transaction = await _db.Database.BeginTransactionAsync(ct);
        var delivery = await _db.Deliveries
            .FromSqlInterpolated($"""
                SELECT * FROM "Deliveries"
                WHERE "Id" = {deliveryId} AND "DeliveryManId" = {deliveryManId}
                FOR UPDATE
                """)
            .SingleOrDefaultAsync(ct);

        if (delivery is null)
            return ServiceResult<DeliveryDto>.Missing();

        if (delivery.Status != DeliveryStatus.Pending)
            return ServiceResult<DeliveryDto>.Conflicting("This delivery has already been closed.");

        delivery.Status = status;
        await _db.SaveChangesAsync(ct);
        await transaction.CommitAsync(ct);

        var updated = await _db.Deliveries.AsNoTracking()
            .Include(x => x.DeliveryMan)
            .SingleAsync(x => x.Id == deliveryId, ct);

        return ServiceResult<DeliveryDto>.Success(DeliveryDto.From(updated));
    }
}
