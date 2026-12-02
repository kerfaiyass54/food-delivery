using FoodDelivery.Api.Services;
using Microsoft.AspNetCore.Mvc;
namespace FoodDelivery.Api.Controllers;
[ApiController,Route("api/owners/{ownerId:int}/delivery-men")]
public sealed class OwnerDeliveryMenController : ControllerBase
{
 private readonly IDeliveryManSearchService _deliveryMen; private readonly IOwnerService _owners;
 public OwnerDeliveryMenController(IDeliveryManSearchService deliveryMen,IOwnerService owners){_deliveryMen=deliveryMen;_owners=owners;}
 [HttpGet] public async Task<IActionResult> Search(int ownerId,[FromQuery]string? q,[FromQuery]bool availableOnly=true,CancellationToken ct=default){var owner=await _owners.GetManagedRestaurantAsync(ownerId,ct);if(owner.NotFound)return NotFound();var result=await _deliveryMen.SearchAsync(q,availableOnly,ct);return Ok(result.Value);}
}
