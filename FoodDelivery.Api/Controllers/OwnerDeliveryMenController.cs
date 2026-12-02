using Microsoft.AspNetCore.Authorization;
using FoodDelivery.Api.Services;
using FoodDelivery.Api.Security;
using Microsoft.AspNetCore.Mvc;

namespace FoodDelivery.Api.Controllers;

[ApiController, Authorize(Policy = "OwnerOnly"), Route("api/owners/{ownerId:int}/delivery-men")]
public sealed class OwnerDeliveryMenController : ControllerBase
{
    private readonly IDeliveryManSearchService _deliveryMen;
    public OwnerDeliveryMenController(IDeliveryManSearchService deliveryMen) => _deliveryMen = deliveryMen;

    [HttpGet]
    public async Task<IActionResult> Search(
        int ownerId, [FromQuery] string? q, [FromQuery] bool availableOnly = true, CancellationToken ct = default)
    {
        if (!User.CanAccessResource("owner_id", ownerId)) return Forbid();
        var result = await _deliveryMen.SearchAsync(ownerId, q, availableOnly, ct);
        if (result.NotFound) return NotFound();
        return Ok(result.Value);
    }
}
