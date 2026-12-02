using Microsoft.AspNetCore.Authorization;
using FoodDelivery.Api.Contracts.Commerce;
using FoodDelivery.Api.Services;
using Microsoft.AspNetCore.Mvc;

namespace FoodDelivery.Api.Controllers;

[ApiController, Route("api/owners/{ownerId:int}/deliveries")]
public sealed class OwnerDeliveriesController : ControllerBase
{
    private readonly IOwnerDeliveryService _deliveries;
    public OwnerDeliveriesController(IOwnerDeliveryService deliveries) => _deliveries = deliveries;

    [HttpGet]
    public async Task<IActionResult> Get(int ownerId, CancellationToken ct)
    {
        var result = await _deliveries.GetAllAsync(ownerId, ct);
        if (result.NotFound) return NotFound();
        return Ok(result.Value);
    }

    [HttpPost]
    public async Task<IActionResult> Create(int ownerId, [FromBody] CreateDeliveryRequest request, CancellationToken ct)
    {
        var result = await _deliveries.CreateAsync(ownerId, request.FoodOrderId, request.DeliveryManId, ct);
        if (result.NotFound) return NotFound();
        if (result.Conflict) return Conflict(new ProblemDetails { Detail = result.Error });
        if (!result.Succeeded) return BadRequest(new ProblemDetails { Detail = result.Error });
        return CreatedAtAction(nameof(Get), new { ownerId }, result.Value);
    }

    [HttpPatch("{deliveryId:int}/status")]
    public async Task<IActionResult> UpdateStatus(
        int ownerId, int deliveryId, [FromBody] UpdateDeliveryStatusRequest request, CancellationToken ct)
    {
        var result = await _deliveries.UpdateStatusAsync(ownerId, deliveryId, request.Status.ToString(), ct);
        if (result.NotFound) return NotFound();
        if (result.Conflict) return Conflict(new ProblemDetails { Detail = result.Error });
        if (!result.Succeeded) return BadRequest(new ProblemDetails { Detail = result.Error });
        return Ok(result.Value);
    }
}
