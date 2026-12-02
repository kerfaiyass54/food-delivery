using FoodDelivery.Api.Services;
using Microsoft.AspNetCore.Mvc;
namespace FoodDelivery.Api.Controllers;
[ApiController,Route("api/owners/{ownerId:int}/delivery-men")]
public sealed class OwnerDeliveryMenController(IDeliveryManSearchService deliveryMen,IOwnerService owners):ControllerBase
{
 [HttpGet] public async Task<IActionResult> Search(int ownerId,[FromQuery]string? q,[FromQuery]bool availableOnly=true,CancellationToken ct=default)
 {var owner=await owners.GetManagedRestaurantAsync(ownerId,ct);if(owner.NotFound)return NotFound();var result=await deliveryMen.SearchAsync(q,availableOnly,ct);return Ok(result.Value);}
}
