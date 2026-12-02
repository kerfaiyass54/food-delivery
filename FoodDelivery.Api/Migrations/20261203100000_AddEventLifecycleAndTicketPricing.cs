using FoodDelivery.Api.Data;
using Microsoft.EntityFrameworkCore.Infrastructure;
using Microsoft.EntityFrameworkCore.Migrations;
#nullable disable
namespace FoodDelivery.Api.Migrations;
[DbContext(typeof(FoodDeliveryDbContext))]
[Migration("20261203100000_AddEventLifecycleAndTicketPricing")]
public partial class AddEventLifecycleAndTicketPricing : Migration
{
 protected override void Up(MigrationBuilder migrationBuilder)
 {
  migrationBuilder.AddColumn<decimal>(name: "TicketPrice", table: "Events", type: "numeric(18,2)", precision: 18, scale: 2, nullable: false, defaultValue: 1m);
  migrationBuilder.AddColumn<string>(name: "Status", table: "Events", type: "character varying(20)", maxLength: 20, nullable: false, defaultValue: "Scheduled");
  migrationBuilder.AddColumn<string>(name: "CancellationReason", table: "Events", type: "character varying(500)", maxLength: 500, nullable: true);
  migrationBuilder.AddCheckConstraint(name: "CK_Events_TicketPrice_Positive", table: "Events", sql: "\"TicketPrice\" > 0");
 }
 protected override void Down(MigrationBuilder migrationBuilder)
 {
  migrationBuilder.DropCheckConstraint(name: "CK_Events_TicketPrice_Positive", table: "Events");
  migrationBuilder.DropColumn(name: "TicketPrice", table: "Events");
  migrationBuilder.DropColumn(name: "Status", table: "Events");
  migrationBuilder.DropColumn(name: "CancellationReason", table: "Events");
 }
}
