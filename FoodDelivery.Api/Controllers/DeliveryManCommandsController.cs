using Microsoft.AspNetCore.Authorization;
using FoodDelivery.Api.Contracts.Commerce;
using FoodDelivery.Api.Services;
using Microsoft.AspNetCore.Mvc;

namespace FoodDelivery.Api.Controllers;

[ApiController, Route("api/delivery-men/{deliveryManId:int}/commands")]
public sealed class DeliveryManCommandsController : ControllerBase
{
    private readonly IDeliveryManCommandService _commands;

    public DeliveryManCommandsController(IDeliveryManCommandService commands) =>
        _commands = commands;

    [HttpGet]
    public async Task<IActionResult> GetAssigned(int deliveryManId, CancellationToken ct)
    {
        var result = await _commands.GetAssignedCommandsAsync(deliveryManId, ct);
        if (result.NotFound) return NotFound();
        if (!result.Succeeded) return BadRequest(new ProblemDetails { Detail = result.Error });
        return Ok(result.Value);
    }

    [HttpPatch("{deliveryId:int}/price")]
    public async Task<IActionResult> SetPrice(
        int deliveryManId,
        int deliveryId,
        [FromBody] SetDeliveryPriceRequest request,
        CancellationToken ct)
    {
        var result = await _commands.SetDeliveryPriceAsync(
            deliveryManId, deliveryId, request.Price, ct);

        if (result.NotFound) return NotFound();
        if (result.Conflict) return Conflict(new ProblemDetails { Detail = result.Error });
        if (!result.Succeeded) return BadRequest(new ProblemDetails { Detail = result.Error });
        return Ok(result.Value);
    }

    [HttpPatch("{deliveryId:int}/status")]
    public async Task<IActionResult> UpdateStatus(
        int deliveryManId,
        int deliveryId,
        [FromBody] UpdateDeliveryStatusRequest request,
        CancellationToken ct)
    {
        var result = await _commands.UpdateDeliveryStatusAsync(
            deliveryManId, deliveryId, request.Status, ct);

        if (result.NotFound) return NotFound();
        if (result.Conflict) return Conflict(new ProblemDetails { Detail = result.Error });
        if (!result.Succeeded) return BadRequest(new ProblemDetails { Detail = result.Error });
        return Ok(result.Value);
    }
}
