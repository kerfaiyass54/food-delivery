using FoodDelivery.Api.Contracts.Commerce;
using FoodDelivery.Api.Services;
using Microsoft.AspNetCore.Mvc;
namespace FoodDelivery.Api.Controllers;
[ApiController,Route("api/owners/{ownerId:int}/orders")]
public sealed class OwnerOrdersController : ControllerBase
{
 private readonly IOwnerOrderService _orders; private readonly IDeliveryAssignmentService _assignments;
 public OwnerOrdersController(IOwnerOrderService orders,IDeliveryAssignmentService assignments){_orders=orders;_assignments=assignments;}
 [HttpGet] public async Task<IActionResult> Get(int ownerId,[FromQuery]string? status,CancellationToken ct){var r=await _orders.GetRestaurantOrdersAsync(ownerId,status,ct);if(r.NotFound)return NotFound();if(!r.Succeeded)return BadRequest(new ProblemDetails{Detail=r.Error});return Ok(r.Value);}
 [HttpPost("{orderId:int}/delivery")] public async Task<IActionResult> Assign(int ownerId,int orderId,[FromBody]AssignDeliveryRequest request,CancellationToken ct){var r=await _assignments.AssignAsync(ownerId,orderId,request.DeliveryManId,ct);if(r.NotFound)return NotFound();if(r.Conflict)return Conflict(new ProblemDetails{Detail=r.Error});if(!r.Succeeded)return BadRequest(new ProblemDetails{Detail=r.Error});return Ok(r.Value);}
}
