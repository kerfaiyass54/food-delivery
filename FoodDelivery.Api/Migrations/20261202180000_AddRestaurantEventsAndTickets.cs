using FoodDelivery.Api.Data;
using Microsoft.EntityFrameworkCore.Infrastructure;
using Microsoft.EntityFrameworkCore.Migrations;

#nullable disable

namespace FoodDelivery.Api.Migrations;

[DbContext(typeof(FoodDeliveryDbContext))]
[Migration("20261202180000_AddRestaurantEventsAndTickets")]
public partial class AddRestaurantEventsAndTickets : Migration
{
    protected override void Up(MigrationBuilder migrationBuilder)
    {
        migrationBuilder.CreateTable(
            name: "Events",
            columns: table => new
            {
                Id = table.Column<int>(type: "integer", nullable: false)
                    .Annotation("Npgsql:ValueGenerationStrategy", Npgsql.EntityFrameworkCore.PostgreSQL.Metadata.NpgsqlValueGenerationStrategy.IdentityByDefaultColumn),
                Name = table.Column<string>(type: "character varying(150)", maxLength: 150, nullable: false),
                Date = table.Column<DateOnly>(type: "date", nullable: false),
                Hour = table.Column<TimeOnly>(type: "time without time zone", nullable: false),
                Theme = table.Column<string>(type: "character varying(100)", maxLength: 100, nullable: false),
                Description = table.Column<string>(type: "character varying(2000)", maxLength: 2000, nullable: false),
                RestaurantId = table.Column<int>(type: "integer", nullable: false)
            },
            constraints: table =>
            {
                table.PrimaryKey("PK_Events", x => x.Id);
                table.ForeignKey(
                    name: "FK_Events_Restaurants_RestaurantId",
                    column: x => x.RestaurantId,
                    principalTable: "Restaurants",
                    principalColumn: "Id",
                    onDelete: ReferentialAction.Restrict);
            });

        migrationBuilder.CreateTable(
            name: "Tickets",
            columns: table => new
            {
                Id = table.Column<int>(type: "integer", nullable: false)
                    .Annotation("Npgsql:ValueGenerationStrategy", Npgsql.EntityFrameworkCore.PostgreSQL.Metadata.NpgsqlValueGenerationStrategy.IdentityByDefaultColumn),
                DateBuy = table.Column<DateTimeOffset>(type: "timestamp with time zone", nullable: false, defaultValueSql: "CURRENT_TIMESTAMP"),
                Price = table.Column<decimal>(type: "numeric(18,2)", precision: 18, scale: 2, nullable: false),
                EventId = table.Column<int>(type: "integer", nullable: false),
                ClientId = table.Column<int>(type: "integer", nullable: false)
            },
            constraints: table =>
            {
                table.PrimaryKey("PK_Tickets", x => x.Id);
                table.CheckConstraint("CK_Tickets_Price_Positive", "\"Price\" > 0");
                table.ForeignKey(
                    name: "FK_Tickets_Events_EventId",
                    column: x => x.EventId,
                    principalTable: "Events",
                    principalColumn: "Id",
                    onDelete: ReferentialAction.Restrict);
                table.ForeignKey(
                    name: "FK_Tickets_Clients_ClientId",
                    column: x => x.ClientId,
                    principalTable: "Clients",
                    principalColumn: "Id",
                    onDelete: ReferentialAction.Restrict);
            });

        migrationBuilder.CreateIndex(
            name: "IX_Events_RestaurantId_Date",
            table: "Events",
            columns: new[] { "RestaurantId", "Date" });

        migrationBuilder.CreateIndex(
            name: "IX_Events_Date",
            table: "Events",
            column: "Date");

        migrationBuilder.CreateIndex(
            name: "IX_Tickets_EventId",
            table: "Tickets",
            column: "EventId");

        migrationBuilder.CreateIndex(
            name: "IX_Tickets_ClientId",
            table: "Tickets",
            column: "ClientId");

        migrationBuilder.CreateIndex(
            name: "IX_Tickets_EventId_ClientId",
            table: "Tickets",
            columns: new[] { "EventId", "ClientId" },
            unique: true);
    }

    protected override void Down(MigrationBuilder migrationBuilder)
    {
        migrationBuilder.DropTable(name: "Tickets");
        migrationBuilder.DropTable(name: "Events");
    }
}
