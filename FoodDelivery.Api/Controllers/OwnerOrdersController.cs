using Microsoft.AspNetCore.Authorization;
using FoodDelivery.Api.Services;
using FoodDelivery.Api.Security;
using Microsoft.AspNetCore.Mvc;

namespace FoodDelivery.Api.Controllers;

[ApiController, Authorize(Policy = "OwnerOnly"), Route("api/owners/{ownerId:int}/orders")]
public sealed class OwnerOrdersController : ControllerBase
{
    private readonly IOwnerOrderService _orders;
    public OwnerOrdersController(IOwnerOrderService orders) => _orders = orders;

    [HttpGet]
    public async Task<IActionResult> Get(int ownerId, [FromQuery] string? status, CancellationToken ct)
    {
        if (!User.CanAccessResource("owner_id", ownerId)) return Forbid();
        var result = await _orders.GetRestaurantOrdersAsync(ownerId, status, ct);
        if (result.NotFound) return NotFound();
        if (!result.Succeeded) return BadRequest(new ProblemDetails { Detail = result.Error });
        return Ok(result.Value);
    }
}
