using FoodDelivery.Api.Entities;
using Microsoft.EntityFrameworkCore;

namespace FoodDelivery.Api.Data;

public sealed class FoodDeliveryDbContext : DbContext
{
    public FoodDeliveryDbContext(DbContextOptions<FoodDeliveryDbContext> options) : base(options)
    {
    }

    public DbSet<Restaurant> Restaurants => Set<Restaurant>();
    public DbSet<Owner> Owners => Set<Owner>();
    public DbSet<Chef> Chefs => Set<Chef>();
    public DbSet<Candidature> Candidatures => Set<Candidature>();
    public DbSet<Day> Days => Set<Day>();
    public DbSet<RestaurantOperatingDay> RestaurantOperatingDays => Set<RestaurantOperatingDay>();
    public DbSet<RestaurantOffDay> RestaurantOffDays => Set<RestaurantOffDay>();
    public DbSet<Client> Clients => Set<Client>();
    public DbSet<Product> Products => Set<Product>();
    public DbSet<Purchase> Purchases => Set<Purchase>();
    public DbSet<FoodOrder> Orders => Set<FoodOrder>();
    public DbSet<OrderProduct> OrderProducts => Set<OrderProduct>();
    public DbSet<DeliveryMan> DeliveryMen => Set<DeliveryMan>();
    public DbSet<Delivery> Deliveries => Set<Delivery>();
    public DbSet<Event> Events => Set<Event>();
    public DbSet<Ticket> Tickets => Set<Ticket>();

    protected override void OnModelCreating(ModelBuilder modelBuilder)
    {
        base.OnModelCreating(modelBuilder);

        modelBuilder.Entity<Restaurant>(entity =>
        {
            entity.ToTable("Restaurants");
            entity.HasCheckConstraint("CK_Restaurants_Capacity_Positive", "\"Capacity\" > 0");
            entity.HasIndex(x => x.OwnerId).IsUnique();
            entity.Property(x => x.Budget).HasPrecision(18, 2);
            entity.Property(x => x.Name).IsRequired().HasMaxLength(200);
            entity.Property(x => x.Address).IsRequired().HasMaxLength(300);
            entity.HasOne(x => x.Owner)
                .WithOne(x => x.Restaurant)
                .HasForeignKey<Restaurant>(x => x.OwnerId)
                .OnDelete(DeleteBehavior.Restrict);
        });

        modelBuilder.Entity<Owner>(entity =>
        {
            entity.Property(x => x.Name).IsRequired().HasMaxLength(150);
            entity.Property(x => x.Email).IsRequired().HasMaxLength(254);
            entity.HasIndex(x => x.Email).IsUnique();
        });

        modelBuilder.Entity<Chef>(entity =>
        {
            entity.Property(x => x.Salary).HasPrecision(18, 2);
            entity.HasOne(x => x.Restaurant)
                .WithMany(x => x.Chefs)
                .HasForeignKey(x => x.RestaurantId)
                .OnDelete(DeleteBehavior.SetNull);
        });

        modelBuilder.Entity<Candidature>(entity =>
        {
            entity.Property(x => x.Salary).HasPrecision(18, 2);
            entity.HasOne(x => x.Chef)
                .WithMany(x => x.Candidatures)
                .HasForeignKey(x => x.ChefId)
                .OnDelete(DeleteBehavior.Restrict);
            entity.HasOne(x => x.Restaurant)
                .WithMany(x => x.Candidatures)
                .HasForeignKey(x => x.RestaurantId)
                .OnDelete(DeleteBehavior.Restrict);
            entity.HasIndex(x => new { x.ChefId, x.RestaurantId });
        });

        modelBuilder.Entity<Day>(entity =>
        {
            entity.Property(x => x.Name).IsRequired().HasMaxLength(20);
            entity.HasIndex(x => x.Name).IsUnique();
            entity.HasData(
                new Day { Id = 1, Name = "Monday" },
                new Day { Id = 2, Name = "Tuesday" },
                new Day { Id = 3, Name = "Wednesday" },
                new Day { Id = 4, Name = "Thursday" },
                new Day { Id = 5, Name = "Friday" },
                new Day { Id = 6, Name = "Saturday" },
                new Day { Id = 7, Name = "Sunday" });
        });

        modelBuilder.Entity<RestaurantOperatingDay>(entity =>
        {
            entity.HasKey(x => new { x.RestaurantId, x.DayId });
            entity.HasOne(x => x.Restaurant).WithMany(x => x.OperatingDays)
                .HasForeignKey(x => x.RestaurantId).OnDelete(DeleteBehavior.Cascade);
            entity.HasOne(x => x.Day).WithMany(x => x.OperatingRestaurants)
                .HasForeignKey(x => x.DayId).OnDelete(DeleteBehavior.Restrict);
        });

        modelBuilder.Entity<RestaurantOffDay>(entity =>
        {
            entity.HasKey(x => new { x.RestaurantId, x.DayId });
            entity.HasOne(x => x.Restaurant).WithMany(x => x.OffDays)
                .HasForeignKey(x => x.RestaurantId).OnDelete(DeleteBehavior.Cascade);
            entity.HasOne(x => x.Day).WithMany(x => x.RestaurantsOff)
                .HasForeignKey(x => x.DayId).OnDelete(DeleteBehavior.Restrict);
        });

        modelBuilder.Entity<Client>(entity =>
        {
            entity.Property(x => x.Budget).HasPrecision(18, 2);
            entity.Property(x => x.Weight).HasPrecision(8, 2);
            entity.Property(x => x.Status).HasConversion<string>().HasMaxLength(20);
        });

        modelBuilder.Entity<Product>(entity =>
        {
            entity.HasOne(x => x.Chef).WithMany(x => x.Products).HasForeignKey(x => x.ChefId)
                .OnDelete(DeleteBehavior.Restrict);
            entity.Property(x => x.Price).HasPrecision(18, 2);
            entity.HasCheckConstraint("CK_Products_Stock_NonNegative", "\"Stock\" >= 0");
            entity.HasCheckConstraint("CK_Products_Price_Positive_WhenSet", "\"Price\" IS NULL OR \"Price\" > 0");
            entity.HasIndex(x => new { x.ChefId, x.Name });
        });

        modelBuilder.Entity<Purchase>(entity =>
        {
            entity.Property(x => x.Price).HasPrecision(18, 2);
            entity.HasOne(x => x.Client).WithMany(x => x.Purchases).HasForeignKey(x => x.ClientId)
                .OnDelete(DeleteBehavior.Restrict);
            entity.HasOne(x => x.Product).WithMany(x => x.Purchases).HasForeignKey(x => x.ProductId)
                .OnDelete(DeleteBehavior.Restrict);
        });

        modelBuilder.Entity<FoodOrder>(entity =>
        {
            entity.Property(x => x.Status).HasConversion<string>().HasMaxLength(20);
            entity.Property(x => x.TotalPrice).HasPrecision(18, 2);
            entity.HasOne(x => x.Client).WithMany(x => x.Orders).HasForeignKey(x => x.ClientId)
                .OnDelete(DeleteBehavior.Restrict);
            entity.HasOne(x => x.Chef).WithMany(x => x.Orders).HasForeignKey(x => x.ChefId)
                .OnDelete(DeleteBehavior.Restrict);
            entity.HasIndex(x => new { x.ClientId, x.Date });
            entity.HasIndex(x => new { x.ChefId, x.Date });
        });

        modelBuilder.Entity<OrderProduct>(entity =>
        {
            entity.HasKey(x => new { x.OrderId, x.ProductId });
            entity.HasOne(x => x.Order).WithMany(x => x.Products).HasForeignKey(x => x.OrderId)
                .OnDelete(DeleteBehavior.Cascade);
            entity.HasOne(x => x.Product).WithMany(x => x.OrderProducts).HasForeignKey(x => x.ProductId)
                .OnDelete(DeleteBehavior.Restrict);
        });

        modelBuilder.Entity<DeliveryMan>(entity =>
        {
            entity.Property(x => x.Name).IsRequired().HasMaxLength(150);
            entity.Property(x => x.Speed).HasPrecision(8, 2);
            entity.Property(x => x.Price).HasPrecision(18, 2);
            entity.HasIndex(x => x.Name);
            entity.HasCheckConstraint("CK_DeliveryMen_Speed_Positive", "\"Speed\" > 0");
            entity.HasCheckConstraint("CK_DeliveryMen_Price_NonNegative", "\"Price\" >= 0");
            entity.HasData(
                new DeliveryMan { Id = 1, Name = "Alex Morgan", Speed = 25.00m, Price = 4.50m },
                new DeliveryMan { Id = 2, Name = "Sam Taylor", Speed = 30.00m, Price = 5.00m },
                new DeliveryMan { Id = 3, Name = "Jordan Lee", Speed = 22.00m, Price = 4.00m });
        });

        modelBuilder.Entity<Event>(entity =>
        {
            entity.ToTable("Events");
            entity.Property(x => x.Name).IsRequired().HasMaxLength(150);
            entity.Property(x => x.Theme).IsRequired().HasMaxLength(100);
            entity.Property(x => x.Description).IsRequired().HasMaxLength(2000);
            entity.Property(x => x.Status).IsRequired().HasMaxLength(20);
            entity.Property(x => x.CancellationReason).HasMaxLength(500);
            entity.Property(x => x.TicketPrice).HasPrecision(18, 2);
            entity.HasCheckConstraint("CK_Events_TicketPrice_Positive", "\"TicketPrice\" > 0");
            entity.HasIndex(x => new { x.RestaurantId, x.Date });
            entity.HasIndex(x => x.Date);
            entity.HasOne(x => x.Restaurant).WithMany(x => x.Events)
                .HasForeignKey(x => x.RestaurantId).OnDelete(DeleteBehavior.Restrict);
        });

        modelBuilder.Entity<Ticket>(entity =>
        {
            entity.ToTable("Tickets");
            entity.Property(x => x.Price).HasPrecision(18, 2);
            entity.Property(x => x.DateBuy).HasDefaultValueSql("CURRENT_TIMESTAMP");
            entity.HasCheckConstraint("CK_Tickets_Price_Positive", "\"Price\" > 0");
            entity.HasIndex(x => x.ClientId);
            entity.HasIndex(x => new { x.EventId, x.ClientId }).IsUnique();
            entity.HasOne(x => x.Event).WithMany(x => x.Tickets)
                .HasForeignKey(x => x.EventId).OnDelete(DeleteBehavior.Restrict);
            entity.HasOne(x => x.Client).WithMany(x => x.Tickets)
                .HasForeignKey(x => x.ClientId).OnDelete(DeleteBehavior.Restrict);
        });

        modelBuilder.Entity<Delivery>(entity =>
        {
            entity.Property(x => x.Status).HasConversion<string>().HasMaxLength(20);
            entity.Property(x => x.Price).HasPrecision(18, 2);
            entity.HasCheckConstraint("CK_Deliveries_Price_Positive_WhenSet", "\\\"Price\\\" IS NULL OR \\\"Price\\\" > 0");
            entity.HasIndex(x => x.FoodOrderId).IsUnique();
            entity.HasOne(x => x.FoodOrder).WithOne(x => x.Delivery)
                .HasForeignKey<Delivery>(x => x.FoodOrderId)
                .OnDelete(DeleteBehavior.Restrict);
            entity.HasOne(x => x.DeliveryMan).WithMany(x => x.Deliveries)
                .HasForeignKey(x => x.DeliveryManId)
                .OnDelete(DeleteBehavior.Restrict);
        });
    }
}
