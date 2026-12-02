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
}
