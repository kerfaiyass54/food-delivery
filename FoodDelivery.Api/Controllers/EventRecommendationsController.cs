using Microsoft.AspNetCore.Authorization;
using FoodDelivery.Api.Contracts.EventRecommendations;
using FoodDelivery.Api.Data;
using FoodDelivery.Api.Services.EventRecommendations;
using FoodDelivery.Api.Security;
using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;

namespace FoodDelivery.Api.Controllers;

[ApiController]
[Authorize(Policy = "ClientOnly")]
[Route("api/clients/{clientId:int}/event-recommendations")]
public sealed class EventRecommendationsController : ControllerBase
{
    private readonly FoodDeliveryDbContext _db;
    private readonly IEventRecommendationService _recommendations;

    public EventRecommendationsController(FoodDeliveryDbContext db, IEventRecommendationService recommendations)
    {
        _db = db;
        _recommendations = recommendations;
    }

    [HttpPost]
    public async Task<IActionResult> RequestSuggestions(int clientId, CancellationToken cancellationToken)
    {
        if (!User.CanAccessResource("client_id", clientId)) return Forbid();
        var client = await _db.Clients.AsNoTracking()
            .SingleOrDefaultAsync(x => x.Id == clientId, cancellationToken);
        if (client is null)
            return NotFound(new ProblemDetails { Title = "Client not found." });

        await _recommendations.PublishRequestAsync(
            client.Id, client.Budget, client.City, cancellationToken);
        return Accepted(new
        {
            clientId,
            status = "REQUESTED",
            message = "Your event recommendations are being generated. Retrieve them shortly."
        });
    }

    [HttpGet]
    public async Task<ActionResult<EventRecommendationResponse>> GetLatest(int clientId,
        [FromQuery] int limit = 5, CancellationToken cancellationToken = default)
    {
        if (!User.CanAccessResource("client_id", clientId)) return Forbid();
        if (limit is < 1 or > 5)
            return BadRequest(new ProblemDetails { Title = "Limit must be between 1 and 5." });
        if (!await _db.Clients.AnyAsync(x => x.Id == clientId, cancellationToken))
            return NotFound(new ProblemDetails { Title = "Client not found." });

        return Ok(await _recommendations.GetLatestAsync(clientId, limit, cancellationToken));
    }
}
