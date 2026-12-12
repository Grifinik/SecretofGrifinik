// The world map in the main menu: a dark relief map of an invented land (mountains, river valleys, a long ragged
// coast with bays and islands, open sea to the east), like a sculpted map block on a dark table.
//
// Everything is generated from a fixed height function (no textures, no models): the terrain, the flat sea, the
// slowly drifting fog of war over every place you have not been to, the markers of the places you have been to
// and the dotted line of the helicopter flight. The materials come from Scripts/build_menu.py.
//
// Nothing about places you have not been to is ever created: no marker, no label, no line.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GrifinikWorldMap.generated.h"

class UProceduralMeshComponent;
class UMaterialInterface;
class UMaterialInstanceDynamic;
class USceneComponent;

USTRUCT()
struct FMapReveal
{
	GENERATED_BODY()

	FName Location;
	FVector2D Center = FVector2D::ZeroVector;   // map units (-1..1)
	float Radius = 0.2f;
	float Amount = 0.0f;        // 0 = fogged, 1 = clear
	float Target = 0.0f;
	float Speed = 1.0f;         // amount per second
	float Boost = 0.0f;         // extra radius (0.35 = 35% wider) while the camera comes down to it
	float BoostTarget = 0.0f;
};

USTRUCT()
struct FMapMarker
{
	GENERATED_BODY()

	FName Location;

	UPROPERTY()
	TObjectPtr<UProceduralMeshComponent> Ring;

	UPROPERTY()
	TObjectPtr<UProceduralMeshComponent> Ping;

	UPROPERTY()
	TObjectPtr<UProceduralMeshComponent> Beam;

	UPROPERTY()
	TObjectPtr<UMaterialInstanceDynamic> RingMID;

	UPROPERTY()
	TObjectPtr<UMaterialInstanceDynamic> PingMID;

	UPROPERTY()
	TObjectPtr<UMaterialInstanceDynamic> BeamMID;

	float Appear = 0.0f;     // 0..1 fade in
};

UCLASS()
class SECRETOFGRIFINIK_API AGrifinikWorldMap : public AActor
{
	GENERATED_BODY()

public:
	AGrifinikWorldMap();

	// Materials (set by build_menu.py; loaded from /Game/Menu/Materials when empty)
	UPROPERTY(EditAnywhere, Category = "Map")
	TObjectPtr<UMaterialInterface> TerrainMaterial;

	UPROPERTY(EditAnywhere, Category = "Map")
	TObjectPtr<UMaterialInterface> SideMaterial;

	UPROPERTY(EditAnywhere, Category = "Map")
	TObjectPtr<UMaterialInterface> SeaMaterial;

	UPROPERTY(EditAnywhere, Category = "Map")
	TObjectPtr<UMaterialInterface> TableMaterial;

	UPROPERTY(EditAnywhere, Category = "Map")
	TObjectPtr<UMaterialInterface> FogMaterial;

	UPROPERTY(EditAnywhere, Category = "Map")
	TObjectPtr<UMaterialInterface> MarkerMaterial;

	UPROPERTY(EditAnywhere, Category = "Map")
	TObjectPtr<UMaterialInterface> RouteMaterial;

	/** Half the width of the map in cm (the map is a square). */
	UPROPERTY(EditAnywhere, Category = "Map")
	float HalfSize = 10000.0f;

	/** Height of the highest peaks in cm (the relief is exaggerated so it reads from above). */
	UPROPERTY(EditAnywhere, Category = "Map")
	float HeightScale = 1500.0f;

	UPROPERTY(EditAnywhere, Category = "Map")
	int32 GridResolution = 256;

	UPROPERTY(EditAnywhere, Category = "Map")
	int32 FogResolution = 144;

	/** The colour of the markers (and their beams). */
	UPROPERTY(EditAnywhere, Category = "Map")
	FLinearColor MarkerColor = FLinearColor(1.0f, 0.42f, 0.10f);

	/** Shows the map in the editor viewport too (it is never saved into the level). */
	UPROPERTY(EditAnywhere, Category = "Map")
	bool bPreviewInEditor = true;

	// --- the height function ---------------------------------------------------------------------------------

	/** The map's height at a map position (-1..1 both ways): 0 = sea level, about 1 = the highest peaks. */
	static float HeightAt(float North, float East);
	/** How much a point is in a river (0..1). */
	static float RiverAt(float North, float East);

	FVector MapToWorld(const FVector2D& MapPos) const;
	FVector2D WorldToMap(const FVector& World) const;
	/** The ground (or sea surface) under a map position, in world space. */
	FVector GroundAt(const FVector2D& MapPos) const;

	// --- what the menu asks for --------------------------------------------------------------------------------

	/** Clears the fog and puts markers on these places (no animation). Every other place stays in the fog. */
	void SetVisited(const TArray<FName>& Locations);
	/** Clears the fog around a place over a few seconds (the first visit), and adds its marker. */
	void RevealLocation(FName Location, float Seconds);
	/** Lets the fog roll back over a place (New Game forgets it), and removes its marker. */
	void ForgetLocation(FName Location, float Seconds);
	/** The last place you were: its marker pulses. */
	void SetLastLocation(FName Location);

	/** The dotted line of the helicopter flight: from a place out over the sea into the fog. */
	void ShowRoute(FName From, float Seconds);
	/** The dotted line of a flight from one place to another, drawn over a few seconds (a gentle arc). */
	void ShowRouteBetween(FName From, FName To, float Seconds);
	/** 0..1: how much of the dotted line has been drawn (-1 when there is none). */
	float GetRouteProgress() const { return RouteReveal; }
	void HideRoute();
	/** Fades the dotted line out, then removes it. */
	void FadeOutRoute(float Seconds);
	/** The fog parts a little wider around a place (0 = normal). */
	void SetRevealBoost(FName Location, float Boost);
	bool IsRouteVisible() const;

	/** World point where the label of a marker should be drawn; false when that place has no marker. */
	bool GetLabelAnchor(FName Location, FVector& OutWorld) const;
	TArray<FName> GetMarkerLocations() const;
	/** 0 = clear, about 0.9 = thick fog (for the play test). */
	float GetFogDensityAt(const FVector2D& MapPos) const;
	bool IsRevealAnimating() const;

	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

private:
	void LoadDefaultMaterials();
	void BuildAll();
	void BuildTerrain();
	void BuildFog();
	void UpdateFogAlpha();
	void BuildTable();
	UProceduralMeshComponent* MakeMesh(const TCHAR* Name, int32 SortPriority);
	void AddMarker(FName Location, bool bInstant);
	void RemoveMarker(FName Location);
	void BuildRoute(FName From, FName To = NAME_None);
	FMapReveal* FindReveal(FName Location);
	float RevealAt(float North, float East) const;

	UPROPERTY(VisibleAnywhere, Category = "Map")
	TObjectPtr<USceneComponent> Root;

	UPROPERTY(Transient)
	TObjectPtr<UProceduralMeshComponent> TerrainMesh;

	UPROPERTY(Transient)
	TObjectPtr<UProceduralMeshComponent> SeaMesh;

	UPROPERTY(Transient)
	TObjectPtr<UProceduralMeshComponent> TableMesh;

	UPROPERTY(Transient)
	TObjectPtr<UProceduralMeshComponent> FogMesh;

	UPROPERTY(Transient)
	TObjectPtr<UProceduralMeshComponent> RouteMesh;

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInstanceDynamic> RouteMID;

	UPROPERTY(Transient)
	TArray<FMapMarker> Markers;

	UPROPERTY(Transient)
	TArray<FMapReveal> Reveals;

	FName LastLocation;
	float RouteReveal = -1.0f;    // <0: no route; 0..1 drawn part
	float RouteSpeed = 0.4f;
	float RouteFade = 1.0f;
	float RouteFadeSpeed = 0.0f;
	float Clock = 0.0f;
	bool bFogDirty = true;

	// fog grid (FogResolution+1)^2 per layer
	TArray<FVector> FogVerts;
	TArray<FVector2D> FogMapPos;
	TArray<FVector2D> FogUV;
	TArray<int32> FogTris;
	int32 FogLayers = 2;
};
