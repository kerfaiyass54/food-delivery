using System.Text.Json;

namespace FoodDelivery.Api.Services.AgentKafkaBridge.Handlers;

public interface IMenuLookupHandler
{
    Task<object> HandleAsync(JsonElement payload, CancellationToken cancellationToken);
}
