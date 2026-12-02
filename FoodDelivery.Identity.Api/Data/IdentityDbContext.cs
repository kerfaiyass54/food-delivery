using Microsoft.EntityFrameworkCore;
namespace FoodDelivery.Identity.Api.Data;
public sealed class IdentityDbContext : DbContext {
 public IdentityDbContext(DbContextOptions<IdentityDbContext> options):base(options){}
 public DbSet<IdentityUser> Users => Set<IdentityUser>();
 public DbSet<IdentitySession> Sessions => Set<IdentitySession>();
 protected override void OnModelCreating(ModelBuilder b) {
  b.Entity<IdentityUser>(e=>{e.ToTable("IdentityUsers");e.HasKey(x=>x.Id);e.HasIndex(x=>x.KeycloakId).IsUnique();e.HasIndex(x=>x.Username).IsUnique();e.Property(x=>x.RolesJson).HasColumnType("jsonb");});
  b.Entity<IdentitySession>(e=>{e.ToTable("IdentityUserSessions");e.HasKey(x=>x.Id);e.HasIndex(x=>x.KeycloakSessionId).IsUnique();e.HasIndex(x=>new{x.KeycloakUserId,x.Status});});
 }
}
public sealed class IdentityUser {
 public Guid Id {get;set;}=Guid.NewGuid(); public string KeycloakId {get;set;}=""; public string Username {get;set;}="";
 public string Email {get;set;}=""; public string FirstName {get;set;}=""; public string LastName {get;set;}="";
 public bool Enabled {get;set;} public string RolesJson {get;set;}="[]"; public string SyncStatus {get;set;}="Synced";
 public DateTimeOffset UpdatedAt {get;set;}=DateTimeOffset.UtcNow;
}
public sealed class IdentitySession {
 public Guid Id {get;set;}=Guid.NewGuid(); public string KeycloakSessionId {get;set;}=""; public string KeycloakUserId {get;set;}="";
 public string Username {get;set;}=""; public DateTimeOffset StartedAt {get;set;} public DateTimeOffset? LastSeenAt {get;set;}
 public DateTimeOffset? ClosedAt {get;set;} public string Status {get;set;}="Active"; public string? IpAddress {get;set;}
 public string? CloseReason {get;set;} public DateTimeOffset LastSynchronizedAt {get;set;}=DateTimeOffset.UtcNow;
}