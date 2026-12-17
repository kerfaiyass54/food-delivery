FROM mcr.microsoft.com/dotnet/sdk:6.0 AS build
WORKDIR /src
COPY FoodDelivery.Api.csproj ./
RUN dotnet restore FoodDelivery.Api.csproj
COPY . .
RUN dotnet publish FoodDelivery.Api.csproj -c Release -o /app/publish --no-restore

FROM mcr.microsoft.com/dotnet/aspnet:6.0
WORKDIR /app
ENV ASPNETCORE_URLS=http://+:8080 ASPNETCORE_HTTP_PORTS=8080
EXPOSE 8080
COPY --from=build /app/publish .
RUN groupadd --system app && useradd --system --uid 10001 --gid app app
USER 10001
ENTRYPOINT ["dotnet", "FoodDelivery.Api.dll"]
