FROM mcr.microsoft.com/dotnet/sdk:6.0 AS build
WORKDIR /src
COPY FoodDelivery.Identity.Api.csproj ./
RUN dotnet restore FoodDelivery.Identity.Api.csproj
COPY . .
RUN dotnet publish FoodDelivery.Identity.Api.csproj -c Release -o /app/publish --no-restore

FROM mcr.microsoft.com/dotnet/aspnet:6.0
WORKDIR /app
ENV ASPNETCORE_URLS=http://+:8080 ASPNETCORE_HTTP_PORTS=8080
EXPOSE 8080
COPY --from=build /app/publish .
USER $APP_UID
ENTRYPOINT ["dotnet", "FoodDelivery.Identity.Api.dll"]
