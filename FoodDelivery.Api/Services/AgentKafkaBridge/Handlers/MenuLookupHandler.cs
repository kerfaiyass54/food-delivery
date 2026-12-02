using System.Text.Json;
using FoodDelivery.Api.Data;
using Microsoft.EntityFrameworkCore;

namespace FoodDelivery.Api.Services.AgentKafkaBridge.Handlers;

public sealed class MenuLookupHandler : IMenuLookupHandler
{
    private readonly FoodDeliveryDbContext _dbContext;

    public MenuLookupHandler(FoodDeliveryDbContext dbContext) => _dbContext = dbContext;

    public async Task<object> HandleAsync(JsonElement payload, CancellationToken cancellationToken)
    {
        var ownerId = payload.GetProperty("ownerId").GetInt32();
        var restaurant = await _dbContext.Restaurants
            .AsNoTracking()
            .Include(item => item.OperatingDays).ThenInclude(item => item.Day)
            .Include(item => item.OffDays).ThenInclude(item => item.Day)
            .SingleOrDefaultAsync(item => item.OwnerId == ownerId, cancellationToken);

        if (restaurant is null)
            throw new InvalidOperationException("The owner's restaurant was not found.");

        var meals = await _dbContext.Products
            .AsNoTracking()
            .Where(item => item.Chef.RestaurantId == restaurant.Id && item.Stock > 0)
            .OrderBy(item => item.Name)
            .Select(item => new
            {
                item.Id, item.Name, item.Type, item.Stock, item.Price, item.ChefId, item.CookDate
            })
            .ToListAsync(cancellationToken);

        return new
        {
            meals,
            restaurantSchedule = new
            {
                timeOpen = restaurant.TimeOpen.HasValue ? restaurant.TimeOpen.Value.ToString("HH:mm:ss") : null,
                timeClose = restaurant.TimeClose.HasValue ? restaurant.TimeClose.Value.ToString("HH:mm:ss") : null,
                operatingDays = restaurant.OperatingDays.Select(item => item.Day.Name).ToArray(),
                offDays = restaurant.OffDays.Select(item => item.Day.Name).ToArray()
            }
        };
    }
}
