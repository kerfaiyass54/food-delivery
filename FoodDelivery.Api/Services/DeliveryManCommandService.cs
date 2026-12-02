using FoodDelivery.Api.Contracts.Commerce;
using FoodDelivery.Api.Data;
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
}
