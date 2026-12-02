using FoodDelivery.Identity.Api.Contracts;
using FoodDelivery.Identity.Api.Services;
using Microsoft.AspNetCore.Mvc;
using Microsoft.AspNetCore.Authorization;
namespace FoodDelivery.Identity.Api.Controllers;
[ApiController][Authorize(Policy = "AdminOnly")][Route("api/identity/users")]
public sealed class IdentityUsersController : ControllerBase {
 readonly IIdentityService service;public IdentityUsersController(IIdentityService s)=>service=s;
 [HttpPost] public async Task<ActionResult<UserResponse>> Create(CreateUserRequest r,CancellationToken ct){var u=await service.CreateAsync(r,ct);return CreatedAtAction(nameof(Get),new{id=u.Id},u);}
 [HttpGet("{id}")] public Task<UserResponse> Get(string id,CancellationToken ct)=>service.GetAsync(id,ct);
 [HttpPut("{id}")] public Task<UserResponse> Update(string id,UpdateUserRequest r,CancellationToken ct)=>service.UpdateAsync(id,r,ct);
 [HttpDelete("{id}")] public async Task<IActionResult> Delete(string id,CancellationToken ct){await service.DeleteAsync(id,ct);return NoContent();}
 [HttpPut("{id}/roles")] public Task<UserResponse> Roles(string id,RolesRequest r,CancellationToken ct)=>service.RolesAsync(id,r.Roles,ct);
 [HttpPut("{id}/password")] public async Task<IActionResult> Password(string id,ChangePasswordRequest r,CancellationToken ct){await service.PasswordAsync(id,r,ct);return NoContent();}
 [HttpGet("{id}/sessions")] public Task<IReadOnlyCollection<SessionResponse>> Sessions(string id,CancellationToken ct)=>service.SessionsAsync(id,ct);
 [HttpDelete("{id}/sessions/{sessionId}")] public async Task<IActionResult> CloseSession(string id,string sessionId,CancellationToken ct){await service.CloseSessionAsync(id,sessionId,ct);return NoContent();}
 [HttpDelete("{id}/sessions")] public async Task<IActionResult> CloseAll(string id,CancellationToken ct){await service.CloseAllAsync(id,ct);return NoContent();}
}