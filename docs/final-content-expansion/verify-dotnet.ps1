$ErrorActionPreference='Stop'
$root=Join-Path $PWD 'tmp/bank-expansion/netcheck'
New-Item -ItemType Directory -Force -Path $root | Out-Null
Set-Content "$root/check.csproj" '<Project Sdk="Microsoft.NET.Sdk.Web"><PropertyGroup><TargetFramework>net10.0</TargetFramework><ImplicitUsings>enable</ImplicitUsings><Nullable>enable</Nullable><NuGetAudit>false</NuGetAudit></PropertyGroup></Project>'
Set-Content "$root/NuGet.Config" '<configuration><packageSources><clear /></packageSources></configuration>'
Set-Content "$root/Program.cs" @'
using Microsoft.AspNetCore.Mvc;
using Microsoft.AspNetCore.Routing;
using System.ComponentModel.DataAnnotations;

var builder = WebApplication.CreateBuilder(args);
builder.Services.AddProblemDetails();
builder.Services.AddValidation();
var app = builder.Build();
var todos = app.MapGroup("/todos").WithTags("Todos");
todos.MapGet("/{id}", GetOne);
app.MapPut("/todos/{id}", ([FromRoute] int id, [FromBody] Product input) => TypedResults.Ok(input))
   .AddEndpointFilter(async (ctx,next) => {
       var r = await next(ctx);
       return r;
   });
static IResult GetOne(int id) => TypedResults.Ok(id);
var routes = ((IEndpointRouteBuilder)app).DataSources.SelectMany(d=>d.Endpoints).OfType<RouteEndpoint>().ToArray();
foreach (var verb in new[]{"GET","PUT"}) {
    if (!routes.Any(e=>e.RoutePattern.RawText=="/todos/{id}" && e.Metadata.GetMetadata<HttpMethodMetadata>()!.HttpMethods.Contains(verb)))
        throw new Exception(verb);
}
var error = TypedResults.Problem(title:"Invalid ID", statusCode:400);
if (error.ProblemDetails.Status != 400 || error.ProblemDetails.Title!="Invalid ID" || TypedResults.Ok(1).StatusCode!=200)
    throw new Exception("results");
var argsInfo = typeof(Product).GetConstructors()[0].GetParameters();
foreach(var x in new[]{new Product("A",1000),new Product("",1),new Product("A",1001),new Product("B",-1)}) {
    bool valid=argsInfo.All(p=>p.GetCustomAttributes(false).OfType<ValidationAttribute>().All(v=>v.IsValid(p.Name=="Qty"?(object)x.Qty:x.Name)));
    if(valid!=(x.Qty==1000))throw new Exception("annotations");
}
Console.WriteLine("OK GET and PUT routes, ProblemDetails, Ok, 4 Product cases");
record Product([Required] string Name,[Range(1,1000)] int Qty);
'@
dotnet build "$root/check.csproj" --configfile "$root/NuGet.Config" --verbosity quiet
if ($LASTEXITCODE) {throw 'Build failed'}
dotnet "$root/bin/Debug/net10.0/check.dll"
if ($LASTEXITCODE) {throw 'Check failed'}
