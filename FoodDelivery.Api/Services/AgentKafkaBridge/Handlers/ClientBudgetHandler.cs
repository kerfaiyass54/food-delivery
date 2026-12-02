using System.Text.Json;
using FoodDelivery.Api.Data;
using Microsoft.EntityFrameworkCore;

namespace FoodDelivery.Api.Services.AgentKafkaBridge.Handlers;

public sealed class ClientBudgetHandler : IClientBudgetHandler
{
    private readonly FoodDeliveryDbContext _dbContext;

    public ClientBudgetHandler(FoodDeliveryDbContext dbContext) => _dbContext = dbContext;

    public async Task<object> HandleAsync(JsonElement payload, CancellationToken cancellationToken)
    {
        var clientId = payload.GetProperty("clientId").GetInt32();
        var ownerId = payload.GetProperty("ownerId").GetInt32();

        var client = await _dbContext.Clients.AsNoTracking()
            .SingleOrDefaultAsync(item => item.Id == clientId, cancellationToken);
        if (client is null)
            throw new InvalidOperationException("The selected client was not found.");

        var restaurantId = await _dbContext.Restaurants.AsNoTracking()
            .Where(item => item.OwnerId == ownerId)
            .Select(item => (int?)item.Id)
            .SingleOrDefaultAsync(cancellationToken);
        if (restaurantId is null)
            throw new InvalidOperationException("The owner's restaurant was not found.");

        var availableProducts = await _dbContext.Products.AsNoTracking()
            .Where(item => item.Chef.RestaurantId == restaurantId.Value
                && item.Stock > 0 && item.Price.HasValue && item.Price.Value > 0)
            .OrderBy(item => item.Price)
            .Select(item => new
            {
                productId = item.Id,
                productName = item.Name,
                category = item.Type,
                stock = item.Stock,
                unitPrice = item.Price
            })
            .ToListAsync(cancellationToken);

        return new
        {
            clientId = client.Id,
            budget = client.Budget,
            currency = "EUR",
            weight = client.Weight,
            clientStatus = client.Status.ToString(),
            availableProducts
        };
    }
}
