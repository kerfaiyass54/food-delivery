using System.Text.Json;

namespace FoodDelivery.Api.Services.AgentKafkaBridge.Handlers;

public interface IClientBudgetHandler
{
    Task<object> HandleAsync(JsonElement payload, CancellationToken cancellationToken);
}
