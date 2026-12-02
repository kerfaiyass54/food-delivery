using Microsoft.AspNetCore.Authorization;
using FoodDelivery.Api.Contracts.Restaurants;
using FoodDelivery.Api.Data;
using FoodDelivery.Api.Security;
using Microsoft.EntityFrameworkCore;
using FoodDelivery.Api.Services;
using Microsoft.AspNetCore.Mvc;

namespace FoodDelivery.Api.Controllers;

[ApiController]
[Authorize]
[Route("api/restaurants")]
public sealed class RestaurantsController : ControllerBase
{
    private readonly FoodDeliveryDbContext _db;
    private readonly IRestaurantService _restaurantService;
    private readonly IRestaurantSearchService _searchService;
    private readonly ILogger<RestaurantsController> _logger;

    public RestaurantsController(FoodDeliveryDbContext db, IRestaurantService restaurantService, IRestaurantSearchService searchService,
        ILogger<RestaurantsController> logger)
    {
        _db = db;
        _restaurantService = restaurantService;
        _searchService = searchService;
        _logger = logger;
    }

    [HttpGet]
    [ProducesResponseType(typeof(PagedResultDto<RestaurantSummaryDto>), StatusCodes.Status200OK)]
    [ProducesResponseType(StatusCodes.Status400BadRequest)]
    public async Task<ActionResult<PagedResultDto<RestaurantSummaryDto>>> Search(
        [FromQuery] string? filter, [FromQuery] int page = 1, [FromQuery] int pageSize = 20,
        [FromQuery] string? sortBy = "name", [FromQuery] bool descending = false,
        CancellationToken cancellationToken = default) =>
        ControllerResultMapper.Map(this, await _searchService.SearchAsync(filter, page, pageSize,
            sortBy, descending, cancellationToken), _logger);

    [HttpGet("{id:int}")]
    [ProducesResponseType(typeof(RestaurantDetailsDto), StatusCodes.Status200OK)]
    [ProducesResponseType(StatusCodes.Status404NotFound)]
    public async Task<ActionResult<RestaurantDetailsDto>> GetById(int id, CancellationToken cancellationToken)
    {
        _logger.LogInformation("Received restaurant lookup for {RestaurantId}", id);
        return ControllerResultMapper.Map(this,
            await _restaurantService.GetByIdAsync(id, cancellationToken), _logger);
    }

    [Authorize(Policy = "OwnerOnly")]
    [HttpPut("{id:int}/capacity")]
    [ProducesResponseType(typeof(RestaurantDetailsDto), StatusCodes.Status200OK)]
    [ProducesResponseType(StatusCodes.Status400BadRequest)]
    [ProducesResponseType(StatusCodes.Status404NotFound)]
    public async Task<ActionResult<RestaurantDetailsDto>> UpdateCapacity(int id,
        [FromBody] UpdateRestaurantCapacityRequest request, CancellationToken cancellationToken)
    {
        if (!await User.CanManageRestaurantAsync(_db, id, cancellationToken)) return Forbid();
        _logger.LogInformation("Received capacity update for restaurant {RestaurantId}", id);
        return ControllerResultMapper.Map(this,
            await _restaurantService.UpdateCapacityAsync(id, request.Capacity, cancellationToken), _logger);
    }

    [Authorize(Policy = "OwnerOnly")]
    [HttpPut("{id:int}/days")]
    [ProducesResponseType(typeof(RestaurantDetailsDto), StatusCodes.Status200OK)]
    [ProducesResponseType(StatusCodes.Status400BadRequest)]
    [ProducesResponseType(StatusCodes.Status404NotFound)]
    public async Task<ActionResult<RestaurantDetailsDto>> UpdateDays(int id,
        [FromBody] UpdateRestaurantDaysRequest request, CancellationToken cancellationToken)
    {
        if (!await User.CanManageRestaurantAsync(_db, id, cancellationToken)) return Forbid();
        _logger.LogInformation("Received schedule-day update for restaurant {RestaurantId}", id);
        return ControllerResultMapper.Map(this, await _restaurantService.UpdateDaysAsync(
            id, request.OperatingDayIds, request.OffDayIds, cancellationToken), _logger);
    }

    [Authorize(Policy = "OwnerOnly")]
    [HttpPut("{id:int}/opening-hours")]
    [ProducesResponseType(typeof(RestaurantDetailsDto), StatusCodes.Status200OK)]
    [ProducesResponseType(StatusCodes.Status400BadRequest)]
    [ProducesResponseType(StatusCodes.Status404NotFound)]
    public async Task<ActionResult<RestaurantDetailsDto>> UpdateOpeningHours(int id,
        [FromBody] UpdateRestaurantOpeningHoursRequest request, CancellationToken cancellationToken)
    {
        if (!await User.CanManageRestaurantAsync(_db, id, cancellationToken)) return Forbid();
        _logger.LogInformation("Received opening-hours update for restaurant {RestaurantId}", id);
        return ControllerResultMapper.Map(this, await _restaurantService.UpdateOpeningHoursAsync(
            id, request.OpensAt, request.ClosesAt, cancellationToken), _logger);
    }
}
