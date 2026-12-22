using System.Text.Json;
using FoodDelivery.Api.Contracts.Restaurants;
using FoodDelivery.Api.Data.Restaurants;
using Microsoft.Extensions.Caching.Distributed;

namespace FoodDelivery.Api.Services;

public sealed class RestaurantService : IRestaurantService
{
    private static readonly JsonSerializerOptions CacheJsonOptions = new(JsonSerializerDefaults.Web);
    private static readonly DistributedCacheEntryOptions CacheEntryOptions = new()
    {
        AbsoluteExpirationRelativeToNow = TimeSpan.FromMinutes(10)
    };

    private readonly IRestaurantRepository _restaurantRepository;
    private readonly IDistributedCache _cache;
    private readonly ILogger<RestaurantService> _logger;

    public RestaurantService(
        IRestaurantRepository restaurantRepository,
        IDistributedCache cache,
        ILogger<RestaurantService> logger)
    {
        _restaurantRepository = restaurantRepository;
        _cache = cache;
        _logger = logger;
    }

    public async Task<ServiceResult<RestaurantDetailsDto>> GetByIdAsync(
        int restaurantId,
        CancellationToken cancellationToken)
    {
        var cacheKey = GetCacheKey(restaurantId);
        var cached = await TryGetCachedAsync(cacheKey, cancellationToken);
        if (cached is not null)
        {
            return ServiceResult<RestaurantDetailsDto>.Success(cached);
        }

        var restaurant = await _restaurantRepository.GetByIdAsync(restaurantId, cancellationToken);
        if (restaurant is null)
        {
            _logger.LogInformation("Restaurant {RestaurantId} was not found", restaurantId);
            return ServiceResult<RestaurantDetailsDto>.Missing();
        }

        var details = RestaurantDetailsDto.FromEntity(restaurant);
        await TrySetCachedAsync(cacheKey, details, cancellationToken);
        _logger.LogInformation("Loaded restaurant {RestaurantId}", restaurantId);
        return ServiceResult<RestaurantDetailsDto>.Success(details);
    }

    public async Task<ServiceResult<RestaurantDetailsDto>> UpdateCapacityAsync(
        int restaurantId,
        int capacity,
        CancellationToken cancellationToken)
    {
        if (capacity <= 0)
        {
            return ServiceResult<RestaurantDetailsDto>.Invalid("Capacity must be greater than zero.");
        }

        if (!await _restaurantRepository.UpdateCapacityAsync(restaurantId, capacity, cancellationToken))
        {
            _logger.LogInformation("Cannot update capacity; restaurant {RestaurantId} was not found", restaurantId);
            return ServiceResult<RestaurantDetailsDto>.Missing();
        }

        await InvalidateAsync(restaurantId, cancellationToken);
        _logger.LogInformation("Updated capacity for restaurant {RestaurantId} to {Capacity}", restaurantId, capacity);
        return await GetByIdAsync(restaurantId, cancellationToken);
    }

    public async Task<ServiceResult<RestaurantDetailsDto>> UpdateDaysAsync(
        int restaurantId,
        int[] operatingDayIds,
        int[] offDayIds,
        CancellationToken cancellationToken)
    {
        if (operatingDayIds is null || offDayIds is null)
        {
            return ServiceResult<RestaurantDetailsDto>.Invalid("OperatingDayIds and OffDayIds are required.");
        }

        if (operatingDayIds.Distinct().Count() != operatingDayIds.Length ||
            offDayIds.Distinct().Count() != offDayIds.Length)
        {
            return ServiceResult<RestaurantDetailsDto>.Invalid("A day cannot appear more than once in either list.");
        }

        if (operatingDayIds.Intersect(offDayIds).Any())
        {
            return ServiceResult<RestaurantDetailsDto>.Invalid("A day cannot be both an operating day and a day off.");
        }

        var allDayIds = operatingDayIds.Concat(offDayIds).ToArray();
        if (!await _restaurantRepository.AllDaysExistAsync(allDayIds, cancellationToken))
        {
            return ServiceResult<RestaurantDetailsDto>.Invalid(
                "One or more day IDs do not exist. Valid IDs are 1 through 7.");
        }

        if (!await _restaurantRepository.UpdateDaysAsync(restaurantId, operatingDayIds, offDayIds, cancellationToken))
        {
            _logger.LogInformation("Cannot update days; restaurant {RestaurantId} was not found", restaurantId);
            return ServiceResult<RestaurantDetailsDto>.Missing();
        }

        await InvalidateAsync(restaurantId, cancellationToken);
        _logger.LogInformation("Updated operating days and days off for restaurant {RestaurantId}", restaurantId);
        return await GetByIdAsync(restaurantId, cancellationToken);
    }

    public async Task<ServiceResult<RestaurantDetailsDto>> UpdateOpeningHoursAsync(
        int restaurantId,
        TimeOnly opensAt,
        TimeOnly closesAt,
        CancellationToken cancellationToken)
    {
        if (closesAt <= opensAt)
        {
            return ServiceResult<RestaurantDetailsDto>.Invalid("ClosesAt must be later than OpensAt on the same day.");
        }

        if (!await _restaurantRepository.UpdateOpeningHoursAsync(restaurantId, opensAt, closesAt, cancellationToken))
        {
            _logger.LogInformation("Cannot update opening hours; restaurant {RestaurantId} was not found", restaurantId);
            return ServiceResult<RestaurantDetailsDto>.Missing();
        }

        await InvalidateAsync(restaurantId, cancellationToken);
        _logger.LogInformation(
            "Updated opening hours for restaurant {RestaurantId}: {OpensAt} to {ClosesAt}",
            restaurantId, opensAt, closesAt);
        return await GetByIdAsync(restaurantId, cancellationToken);
    }

    private static string GetCacheKey(int restaurantId) => $"restaurant:details:{restaurantId}";

    private async Task<RestaurantDetailsDto?> TryGetCachedAsync(string key, CancellationToken cancellationToken)
    {
        try
        {
            var json = await _cache.GetStringAsync(key, cancellationToken);
            return json is null ? null : JsonSerializer.Deserialize<RestaurantDetailsDto>(json, CacheJsonOptions);
        }
        catch (Exception exception)
        {
            _logger.LogWarning(exception, "Redis read failed for cache key {CacheKey}; loading from PostgreSQL", key);
            return null;
        }
    }

    private async Task TrySetCachedAsync(
        string key,
        RestaurantDetailsDto value,
        CancellationToken cancellationToken)
    {
        try
        {
            var json = JsonSerializer.Serialize(value, CacheJsonOptions);
            await _cache.SetStringAsync(key, json, CacheEntryOptions, cancellationToken);
        }
        catch (Exception exception)
        {
            _logger.LogWarning(exception, "Redis write failed for cache key {CacheKey}", key);
        }
    }

    private async Task InvalidateAsync(int restaurantId, CancellationToken cancellationToken)
    {
        try
        {
            await _cache.RemoveAsync(GetCacheKey(restaurantId), cancellationToken);
        }
        catch (Exception exception)
        {
            _logger.LogWarning(
                exception,
                "Redis invalidation failed for restaurant {RestaurantId}; the entry will expire by TTL",
                restaurantId);
        }
    }
}
