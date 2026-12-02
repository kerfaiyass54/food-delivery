using FoodDelivery.Api.Contracts.Commerce;
using FoodDelivery.Api.Data;
using FoodDelivery.Api.Entities;
using Microsoft.EntityFrameworkCore;

namespace FoodDelivery.Api.Services;

public interface IOrderService
{
    Task<ServiceResult<OrderDto>> CreateAsync(int clientId, CreateOrderRequest request, CancellationToken ct);
    Task<ServiceResult<IReadOnlyList<OrderDto>>> GetByChefAsync(int chefId, CancellationToken ct);
    Task<ServiceResult<OrderDto>> LaunchAsync(int chefId, int orderId, CancellationToken ct);
}

public sealed class OrderService : IOrderService
{
    private readonly FoodDeliveryDbContext _db;

    public OrderService(FoodDeliveryDbContext db) => _db = db;

    public async Task<ServiceResult<OrderDto>> CreateAsync(
        int clientId,
        CreateOrderRequest request,
        CancellationToken ct)
    {
        if (request.Products.Count == 0 ||
            request.Products.GroupBy(x => x.ProductId).Any(group => group.Count() > 1))
            return ServiceResult<OrderDto>.Invalid("An order requires unique product IDs.");

        await using var transaction = await _db.Database.BeginTransactionAsync(ct);

        var client = await _db.Clients.SingleOrDefaultAsync(x => x.Id == clientId, ct);
        if (client is null)
            return ServiceResult<OrderDto>.Missing();

        var productIds = request.Products.Select(x => x.ProductId).ToArray();
        var products = await _db.Products
            .FromSqlInterpolated($"SELECT * FROM \"Products\" WHERE \"Id\" = ANY ({productIds}) ORDER BY \"Id\" FOR UPDATE")
            .ToListAsync(ct);

        if (products.Count != productIds.Length)
            return ServiceResult<OrderDto>.Missing();

        if (products.Select(product => product.ChefId).Distinct().Count() != 1)
            return ServiceResult<OrderDto>.Invalid("All products in one order must be prepared by the same chef.");

        var productsById = products.ToDictionary(x => x.Id);
        foreach (var line in request.Products)
        {
            var product = productsById[line.ProductId];
            if (product.Stock < line.Quantity)
                return ServiceResult<OrderDto>.Conflicting($"Insufficient stock for product {product.Id}.");
        }

        // Orders store client and product quantities only; there is no ChefId on an order.
        var order = new FoodOrder
        {
            ClientId = clientId,
            Date = DateTimeOffset.UtcNow,
            Time = request.Time
        };

        foreach (var line in request.Products)
        {
            var product = productsById[line.ProductId];
            product.Stock -= line.Quantity;
            order.Products.Add(new OrderProduct { ProductId = product.Id, Quantity = line.Quantity });
        }

        _db.Orders.Add(order);
        await _db.SaveChangesAsync(ct);
        await _db.Entry(order).Collection(x => x.Products).Query().Include(x => x.Product).LoadAsync(ct);
        await transaction.CommitAsync(ct);

        return ServiceResult<OrderDto>.Success(OrderDto.From(order));
    }

    public async Task<ServiceResult<IReadOnlyList<OrderDto>>> GetByChefAsync(int chefId, CancellationToken ct)
    {
        if (!await _db.Chefs.AnyAsync(x => x.Id == chefId, ct))
            return ServiceResult<IReadOnlyList<OrderDto>>.Missing();

        var orders = await _db.Orders
            .AsNoTracking()
            .Where(order => order.Products.Any(line => line.Product.ChefId == chefId))
            .Include(order => order.Products)
            .ThenInclude(line => line.Product)
            .OrderByDescending(order => order.Date)
            .ToListAsync(ct);

        return ServiceResult<IReadOnlyList<OrderDto>>.Success(orders.Select(OrderDto.From).ToArray());
    }

    public async Task<ServiceResult<OrderDto>> LaunchAsync(int chefId, int orderId, CancellationToken ct)
    {
        await using var transaction = await _db.Database.BeginTransactionAsync(ct);

        var order = await _db.Orders
            .FromSqlInterpolated(
                $"SELECT o.* FROM \"Orders\" AS o WHERE o.\"Id\" = {orderId} AND EXISTS (SELECT 1 FROM \"OrderProducts\" AS op INNER JOIN \"Products\" AS p ON p.\"Id\" = op.\"ProductId\" WHERE op.\"OrderId\" = o.\"Id\" AND p.\"ChefId\" = {chefId}) FOR UPDATE OF o")
            .SingleOrDefaultAsync(ct);

        if (order is null)
            return ServiceResult<OrderDto>.Missing();

        if (order.Status != OrderStatus.Pending)
            return ServiceResult<OrderDto>.Conflicting("Only pending orders can be launched.");

        order.Status = OrderStatus.Launched;
        await _db.SaveChangesAsync(ct);
        await _db.Entry(order).Collection(x => x.Products).Query().Include(x => x.Product).LoadAsync(ct);
        await transaction.CommitAsync(ct);

        return ServiceResult<OrderDto>.Success(OrderDto.From(order));
    }
}
