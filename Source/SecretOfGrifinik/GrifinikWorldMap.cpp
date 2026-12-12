#include "GrifinikWorldMap.h"

#include "Components/SceneComponent.h"
#include "Engine/World.h"
#include "GrifinikWorldData.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "ProceduralMeshComponent.h"

// ---------------------------------------------------------------------------------------------------------------
// Noise (deterministic: the same map every time, on every machine)
// ---------------------------------------------------------------------------------------------------------------

namespace
{
	FORCEINLINE uint32 Hash2(int32 X, int32 Y, uint32 Seed)
	{
		uint32 H = (uint32)X * 0x8da6b343u ^ (uint32)Y * 0xd8163841u ^ (Seed + 1u) * 0xcb1ab31fu;
		H ^= H >> 13;
		H *= 0x5bd1e995u;
		H ^= H >> 15;
		return H;
	}

	FORCEINLINE float Grad(uint32 H, float Dx, float Dy)
	{
		const float A = (float)(H & 0xffffu) * (2.0f * PI / 65536.0f);
		return FMath::Cos(A) * Dx + FMath::Sin(A) * Dy;
	}

	FORCEINLINE float Fade(float T)
	{
		return T * T * T * (T * (T * 6.0f - 15.0f) + 10.0f);
	}

	/** Gradient noise, about -1..1 */
	float Noise(float X, float Y, uint32 Seed)
	{
		const int32 IX = FMath::FloorToInt(X);
		const int32 IY = FMath::FloorToInt(Y);
		const float FX = X - IX;
		const float FY = Y - IY;
		const float N00 = Grad(Hash2(IX, IY, Seed), FX, FY);
		const float N10 = Grad(Hash2(IX + 1, IY, Seed), FX - 1.0f, FY);
		const float N01 = Grad(Hash2(IX, IY + 1, Seed), FX, FY - 1.0f);
		const float N11 = Grad(Hash2(IX + 1, IY + 1, Seed), FX - 1.0f, FY - 1.0f);
		const float U = Fade(FX);
		const float V = Fade(FY);
		return FMath::Lerp(FMath::Lerp(N00, N10, U), FMath::Lerp(N01, N11, U), V) * 1.42f;
	}

	float Fbm(float X, float Y, int32 Octaves, uint32 Seed)
	{
		float Sum = 0.0f, Amp = 1.0f, Norm = 0.0f, F = 1.0f;
		for (int32 i = 0; i < Octaves; ++i)
		{
			Sum += Amp * Noise(X * F + i * 17.13f, Y * F - i * 9.71f, Seed + i * 101u);
			Norm += Amp;
			Amp *= 0.5f;
			F *= 2.03f;
		}
		return Sum / Norm;
	}

	/** Sharp mountain ridges, 0..1 */
	float Ridged(float X, float Y, int32 Octaves, uint32 Seed)
	{
		float Sum = 0.0f, Amp = 1.0f, Norm = 0.0f, F = 1.0f, Prev = 1.0f;
		for (int32 i = 0; i < Octaves; ++i)
		{
			float N = 1.0f - FMath::Abs(Noise(X * F + i * 31.7f, Y * F + i * 5.3f, Seed + i * 57u));
			N = N * N;
			Sum += Amp * N * Prev;
			Prev = FMath::Clamp(N * 1.4f, 0.0f, 1.0f);
			Norm += Amp;
			Amp *= 0.5f;
			F *= 2.1f;
		}
		return FMath::Clamp(Sum / Norm, 0.0f, 1.0f);
	}

	FORCEINLINE float Gauss(float X)
	{
		return FMath::Exp(-X * X);
	}

	FORCEINLINE float SmoothStep(float A, float B, float X)
	{
		const float T = FMath::Clamp((X - A) / (B - A), 0.0f, 1.0f);
		return T * T * (3.0f - 2.0f * T);
	}

	float DistSeg(const FVector2D& P, const FVector2D& A, const FVector2D& B)
	{
		const FVector2D AB = B - A;
		const float T = FMath::Clamp(FVector2D::DotProduct(P - A, AB) / FMath::Max(AB.SizeSquared(), 1e-8), 0.0, 1.0);
		return (float)FVector2D::Distance(P, A + AB * T);
	}

	float DistPolyline(const FVector2D& P, const TArray<FVector2D>& Pts)
	{
		float D = TNumericLimits<float>::Max();
		for (int32 i = 0; i + 1 < Pts.Num(); ++i)
		{
			D = FMath::Min(D, DistSeg(P, Pts[i], Pts[i + 1]));
		}
		return D;
	}

	struct FCircle
	{
		float N, E, R;
	};

	// Bays bitten into the coast (north, east, radius)
	const FCircle Bays[] = {
		{-0.55f, 0.33f, 0.09f}, {0.55f, 0.47f, 0.07f}, {-0.18f, 0.45f, 0.055f}, {0.93f, 0.30f, 0.16f}, {-0.88f, 0.26f, 0.12f},
		{0.72f, 0.40f, 0.045f}, {-0.38f, 0.40f, 0.04f},
	};

	// Islands off the east coast (north, east, radius)
	const FCircle Islands[] = {
		{0.62f, 0.71f, 0.070f}, {0.47f, 0.85f, 0.035f}, {0.79f, 0.86f, 0.045f}, {-0.08f, 0.69f, 0.050f},
		{-0.21f, 0.80f, 0.028f}, {-0.48f, 0.63f, 0.075f}, {-0.63f, 0.77f, 0.040f}, {-0.79f, 0.61f, 0.030f},
		{0.26f, 0.63f, 0.022f}, {0.06f, 0.92f, 0.030f}, {-0.36f, 0.93f, 0.020f}, {0.90f, 0.66f, 0.025f},
	};

	const TArray<TArray<FVector2D>>& Rivers()
	{
		static const TArray<TArray<FVector2D>> R = {
			{{-0.62, -0.42}, {-0.50, -0.20}, {-0.43, 0.02}, {-0.36, 0.22}, {-0.31, 0.40}, {-0.29, 0.55}},
			{{0.80, -0.30}, {0.63, -0.06}, {0.49, 0.17}, {0.41, 0.33}, {0.40, 0.56}},
			{{0.05, -0.55}, {-0.20, -0.71}, {-0.55, -0.84}, {-0.90, -0.95}, {-1.10, -1.06}},
			{{0.30, -0.82}, {0.52, -0.90}, {0.78, -0.86}, {1.10, -0.92}},
		};
		return R;
	}

	struct FMapPalette
	{
		static FLinearColor Lerp3(const FLinearColor& A, const FLinearColor& B, float T) { return FMath::Lerp(A, B, FMath::Clamp(T, 0.0f, 1.0f)); }
	};

	/** The muted, desaturated colours of the map, by height (linear colours). */
	FLinearColor TerrainColor(float H, float Steep, float Forest, float River)
	{
		const FLinearColor DeepSea(0.010f, 0.016f, 0.024f);
		const FLinearColor Sea(0.022f, 0.036f, 0.046f);
		const FLinearColor Shallow(0.050f, 0.074f, 0.080f);
		const FLinearColor Shore(0.118f, 0.112f, 0.090f);
		const FLinearColor Lowland(0.060f, 0.070f, 0.050f);
		const FLinearColor ForestC(0.030f, 0.043f, 0.032f);
		const FLinearColor Highland(0.088f, 0.080f, 0.066f);
		const FLinearColor Rock(0.135f, 0.128f, 0.120f);
		const FLinearColor Peak(0.36f, 0.36f, 0.37f);
		const FLinearColor Water(0.030f, 0.050f, 0.062f);

		FLinearColor C;
		if (H < 0.0f)
		{
			C = H < -0.12f ? FMapPalette::Lerp3(Sea, DeepSea, (-H - 0.12f) / 0.3f) : FMapPalette::Lerp3(Shallow, Sea, -H / 0.12f);
			// the shallows run into the shore colour, so the coast has no hard edge
			return FMath::Lerp(C, Shore, SmoothStep(-0.012f, 0.0f, H));
		}
		if (H < 0.025f)
		{
			C = FMapPalette::Lerp3(Shore, Lowland, H / 0.025f);
		}
		else if (H < 0.22f)
		{
			C = FMapPalette::Lerp3(Lowland, Highland, (H - 0.025f) / 0.2f);
			C = FMath::Lerp(C, ForestC, Forest * (1.0f - SmoothStep(0.12f, 0.24f, H)));
		}
		else if (H < 0.62f)
		{
			C = FMapPalette::Lerp3(Highland, Rock, (H - 0.22f) / 0.4f);
			C = FMath::Lerp(C, ForestC, Forest * 0.6f * (1.0f - SmoothStep(0.22f, 0.40f, H)));
		}
		else
		{
			C = FMapPalette::Lerp3(Rock, Peak, (H - 0.62f) / 0.28f);
		}
		C = FMath::Lerp(C, Rock, SmoothStep(0.25f, 0.6f, Steep) * 0.7f);
		C = FMath::Lerp(C, Water, River);
		return C;
	}

	FProcMeshTangent TangentFor(const FVector& N)
	{
		const FVector T = FVector::CrossProduct(FVector(0, 1, 0), N).GetSafeNormal();
		return FProcMeshTangent(T.IsNearlyZero() ? FVector(1, 0, 0) : T, false);
	}
}

// ---------------------------------------------------------------------------------------------------------------
// The height function
// ---------------------------------------------------------------------------------------------------------------

float AGrifinikWorldMap::RiverAt(float North, float East)
{
	const FVector2D Q(North + 0.012f * Fbm(North * 9.0f, East * 9.0f, 2, 41), East + 0.012f * Fbm(North * 9.0f + 3.0f, East * 9.0f, 2, 42));
	float D = TNumericLimits<float>::Max();
	for (const TArray<FVector2D>& R : Rivers())
	{
		D = FMath::Min(D, DistPolyline(Q, R));
	}
	return D;
}

float AGrifinikWorldMap::HeightAt(float North, float East)
{
	// warp the coordinates a little so nothing looks drawn with a ruler
	const float QN = North + 0.09f * Fbm(North * 1.6f + 3.1f, East * 1.6f + 7.7f, 3, 11);
	const float QE = East + 0.09f * Fbm(North * 1.6f + 9.4f, East * 1.6f + 2.2f, 3, 12);
	const FVector2D Q(QN, QE);

	// The mainland lies west of a long meandering coast; the open sea is in the east.
	const float Coast = 0.40f + 0.11f * FMath::Sin(QN * 2.4f + 0.9f) + 0.06f * Fbm(QN * 2.2f + 1.0f, 0.5f, 3, 13);
	float Cont = Coast - QE;
	Cont += 0.075f * Fbm(QN * 5.0f, QE * 5.0f, 5, 14);     // a ragged coast
	Cont += 0.030f * Fbm(QN * 11.0f, QE * 11.0f, 3, 15);
	for (const FCircle& B : Bays)
	{
		Cont -= 0.15f * Gauss((float)FVector2D::Distance(Q, FVector2D(B.N, B.E)) / B.R);
	}
	// a narrow fjord north-east of the facility
	Cont -= 0.11f * Gauss(DistSeg(Q, FVector2D(0.40, 0.52), FVector2D(0.29, 0.37)) / 0.022f);

	// islands
	float IslandDist = -1.0f, IslandR = 0.05f;
	for (int32 i = 0; i < UE_ARRAY_COUNT(Islands); ++i)
	{
		const FCircle& I = Islands[i];
		const float R = I.R * (1.0f + 0.38f * Fbm(QN * 14.0f + i, QE * 14.0f - i, 3, 60 + i));
		const float S = R - (float)FVector2D::Distance(Q, FVector2D(I.N, I.E));
		if (S > IslandDist)
		{
			IslandDist = S;
			IslandR = R;
		}
	}

	const float Hills = 0.5f + 0.5f * Fbm(QN * 4.2f + 20.0f, QE * 4.2f + 20.0f, 5, 21);
	// about the distance to the nearest coast: above 0 on land, below 0 at sea
	const float Land = FMath::Max(Cont, IslandDist * 1.6f);
	float H;
	if (Cont >= 0.0f && Cont >= IslandDist * 1.6f)
	{
		const float Inland = 1.0f - FMath::Exp(-Cont * 7.0f);
		const float Ridge = Ridged(QN * 2.8f, QE * 2.8f, 5, 22);
		const float M1 = Gauss(DistSeg(Q, FVector2D(-1.05, -0.62), FVector2D(1.05, -0.18)) / 0.24f);
		const float M2 = 0.80f * Gauss(DistSeg(Q, FVector2D(0.62, 0.02), FVector2D(-0.30, 0.30)) / 0.11f);
		const float M3 = 0.65f * Gauss((float)FVector2D::Distance(Q, FVector2D(-0.55, -0.20)) / 0.18f);
		const float Mountain = FMath::Max3(M1, M2, M3);
		H = 0.015f + Cont * 0.08f + Inland * (0.07f * Hills + Mountain * (0.20f + 0.80f * Ridge) * 0.95f);
		// river valleys run down from the mountains to the sea
		const float River = Gauss(RiverAt(North, East) / 0.055f);
		H -= River * FMath::Clamp(H - 0.012f, 0.0f, 0.30f) * 0.85f;
		H = FMath::Max(H, 0.004f);
	}
	else if (IslandDist > 0.0f)
	{
		const float S = FMath::Clamp(IslandDist / FMath::Max(IslandR, 0.01f), 0.0f, 1.0f);
		H = 0.010f + 0.22f * FMath::Pow(S, 1.3f) * (0.6f + 0.4f * Hills);
	}
	else
	{
		// the sea floor: shallow near the coast, deep further out
		H = Land * 0.85f + 0.02f * Fbm(QN * 6.0f, QE * 6.0f, 3, 31) * SmoothStep(0.0f, 0.05f, -Land);
		H = FMath::Clamp(H, -0.55f, 0.0f);
	}
	if (Land >= 0.0f)
	{
		// a short beach: the land rises from the sea instead of standing on a little cliff (a cliff would follow the
		// mesh grid and draw the coast as stairs)
		H *= SmoothStep(0.0f, 0.03f, Land);
	}

	// The facility sits on the eastern foothills, in the forest: keep that spot on firm, moderate ground.
	if (const FMapLocation* F = GrifinikWorld::FindLocation(TEXT("facility")))
	{
		const float W = Gauss((float)FVector2D::Distance(FVector2D(North, East), F->MapPosition) / 0.05f);
		H = FMath::Lerp(H, FMath::Clamp(H, 0.20f, 0.36f), W);
	}
	return H;
}

// ---------------------------------------------------------------------------------------------------------------

AGrifinikWorldMap::AGrifinikWorldMap()
{
	PrimaryActorTick.bCanEverTick = true;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;
}

FVector AGrifinikWorldMap::MapToWorld(const FVector2D& MapPos) const
{
	return GetActorTransform().TransformPosition(FVector(MapPos.X * HalfSize, MapPos.Y * HalfSize, 0.0));
}

FVector2D AGrifinikWorldMap::WorldToMap(const FVector& World) const
{
	const FVector L = GetActorTransform().InverseTransformPosition(World);
	return FVector2D(L.X / HalfSize, L.Y / HalfSize);
}

FVector AGrifinikWorldMap::GroundAt(const FVector2D& MapPos) const
{
	const float H = FMath::Max(HeightAt(MapPos.X, MapPos.Y), 0.0f);
	return GetActorTransform().TransformPosition(FVector(MapPos.X * HalfSize, MapPos.Y * HalfSize, H * HeightScale));
}

void AGrifinikWorldMap::LoadDefaultMaterials()
{
	auto Load = [](TObjectPtr<UMaterialInterface>& Slot, const TCHAR* Name)
	{
		if (!Slot)
		{
			Slot = LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/Menu/Materials/%s.%s"), Name, Name), nullptr, LOAD_NoWarn);
		}
	};
	Load(TerrainMaterial, TEXT("M_MapTerrain"));
	Load(SideMaterial, TEXT("M_MapSide"));
	Load(SeaMaterial, TEXT("M_MapSea"));
	Load(TableMaterial, TEXT("M_MapTable"));
	Load(FogMaterial, TEXT("M_MapFog"));
	Load(MarkerMaterial, TEXT("M_MapMarker"));
	Load(RouteMaterial, TEXT("M_MapRoute"));
}

UProceduralMeshComponent* AGrifinikWorldMap::MakeMesh(const TCHAR* Name, int32 SortPriority)
{
	UProceduralMeshComponent* M = NewObject<UProceduralMeshComponent>(this, Name, RF_Transient);
	M->SetupAttachment(Root);
	M->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	M->SetCanEverAffectNavigation(false);
	M->bUseAsyncCooking = true;
	M->TranslucencySortPriority = SortPriority;
	M->RegisterComponent();
	return M;
}

void AGrifinikWorldMap::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	UWorld* World = GetWorld();
	if (World && !World->IsGameWorld() && bPreviewInEditor && !IsTemplate())
	{
		BuildAll();
		SetVisited({});
	}
}

void AGrifinikWorldMap::BeginPlay()
{
	Super::BeginPlay();
	if (!TerrainMesh)
	{
		BuildAll();
	}
}

void AGrifinikWorldMap::BuildAll()
{
	LoadDefaultMaterials();
	if (!TerrainMesh)
	{
		TerrainMesh = MakeMesh(TEXT("Terrain"), 0);
		SeaMesh = MakeMesh(TEXT("Sea"), 0);
		TableMesh = MakeMesh(TEXT("Table"), 0);
		FogMesh = MakeMesh(TEXT("Fog"), 6);
		RouteMesh = MakeMesh(TEXT("Route"), 3);
		TerrainMesh->SetCastShadow(true);
		SeaMesh->SetCastShadow(false);
		TableMesh->SetCastShadow(false);
		FogMesh->SetCastShadow(false);
		RouteMesh->SetCastShadow(false);
	}
	BuildTerrain();
	BuildTable();
	BuildFog();
	bFogDirty = true;
	UpdateFogAlpha();
}

void AGrifinikWorldMap::BuildTerrain()
{
	const int32 Res = FMath::Clamp(GridResolution, 16, 512);
	const int32 V = Res + 1;
	TArray<float> Hs;
	Hs.SetNumUninitialized(V * V);
	TArray<float> Rv;
	Rv.SetNumUninitialized(V * V);
	for (int32 j = 0; j < V; ++j)
	{
		for (int32 i = 0; i < V; ++i)
		{
			const float N = -1.0f + 2.0f * j / Res;
			const float E = -1.0f + 2.0f * i / Res;
			Hs[j * V + i] = HeightAt(N, E);
			Rv[j * V + i] = RiverAt(N, E);
		}
	}

	const float Step = 2.0f * HalfSize / Res;
	auto Z = [&](int32 i, int32 j)
	{
		i = FMath::Clamp(i, 0, Res);
		j = FMath::Clamp(j, 0, Res);
		return FMath::Max(Hs[j * V + i], -0.6f) * HeightScale;
	};

	TArray<FVector> Verts;
	TArray<FVector> Normals;
	TArray<FVector2D> UV;
	TArray<FLinearColor> Colors;
	TArray<FProcMeshTangent> Tangents;
	TArray<int32> Tris;
	Verts.Reserve(V * V);
	Normals.Reserve(V * V);
	UV.Reserve(V * V);
	Colors.Reserve(V * V);
	Tangents.Reserve(V * V);
	for (int32 j = 0; j < V; ++j)
	{
		for (int32 i = 0; i < V; ++i)
		{
			const float N = -1.0f + 2.0f * j / Res;
			const float E = -1.0f + 2.0f * i / Res;
			Verts.Add(FVector(N * HalfSize, E * HalfSize, Z(i, j)));
			// normal from the neighbours (X = north = j, Y = east = i)
			const float DzN = (Z(i, j + 1) - Z(i, j - 1)) / (2.0f * Step);
			const float DzE = (Z(i + 1, j) - Z(i - 1, j)) / (2.0f * Step);
			const FVector Nrm = FVector(-DzN, -DzE, 1.0f).GetSafeNormal();
			Normals.Add(Nrm);
			Tangents.Add(TangentFor(Nrm));
			UV.Add(FVector2D((E + 1.0f) * 0.5f, (1.0f - N) * 0.5f));
			const float H = Hs[j * V + i];
			const float Forest = SmoothStep(0.05f, 0.35f, Fbm(N * 9.0f + 50.0f, E * 9.0f, 3, 77));
			const float River = H > 0.0f ? 0.85f * Gauss(Rv[j * V + i] / 0.0075f) * SmoothStep(0.0f, 0.02f, H) : 0.0f;
			Colors.Add(TerrainColor(H, 1.0f - Nrm.Z, Forest, River));
		}
	}
	Tris.Reserve(Res * Res * 6);
	for (int32 j = 0; j < Res; ++j)
	{
		for (int32 i = 0; i < Res; ++i)
		{
			const int32 A = j * V + i, B = j * V + i + 1, C = (j + 1) * V + i, D = (j + 1) * V + i + 1;
			// wound so the front face looks up (checked again below)
			Tris.Append({A, C, B, B, C, D});
		}
	}
	// sRGB in the vertex colours keeps the dark shades smooth; the material turns them back to linear
	TerrainMesh->CreateMeshSection_LinearColor(0, Verts, Tris, Normals, UV, Colors, Tangents, false, true);

	// The sides of the map block, from the surface (or the sea surface) down to its base.
	const float BaseZ = -0.62f * HeightScale - 150.0f;
	TArray<FVector> SV;
	TArray<FVector> SN;
	TArray<FVector2D> SUV;
	TArray<FLinearColor> SC;
	TArray<FProcMeshTangent> ST;
	TArray<int32> STris;
	auto AddWall = [&](const TArray<FIntPoint>& Edge, const FVector& Out)
	{
		const int32 Start = SV.Num();
		for (int32 k = 0; k < Edge.Num(); ++k)
		{
			const FIntPoint P = Edge[k];
			const float N = -1.0f + 2.0f * P.Y / Res;
			const float E = -1.0f + 2.0f * P.X / Res;
			const float Top = FMath::Max(Z(P.X, P.Y), 0.0f);
			SV.Add(FVector(N * HalfSize, E * HalfSize, Top));
			SV.Add(FVector(N * HalfSize, E * HalfSize, BaseZ));
			for (int32 t = 0; t < 2; ++t)
			{
				SN.Add(Out);
				ST.Add(FProcMeshTangent(FVector::CrossProduct(FVector::UpVector, Out), false));
				SUV.Add(FVector2D((float)k / Edge.Num(), (float)t));
				SC.Add(FLinearColor(0.015f, 0.016f, 0.018f));
			}
		}
		for (int32 k = 0; k + 1 < Edge.Num(); ++k)
		{
			const int32 A = Start + k * 2, B = A + 1, C = A + 2, D = A + 3;
			STris.Append({A, B, C, C, B, D});
		}
	};
	// walk each edge so that, seen from outside, the triangles face out (fixed below by checking the winding)
	TArray<FIntPoint> South, North, West, East;
	for (int32 i = 0; i <= Res; ++i)
	{
		South.Add(FIntPoint(Res - i, 0));     // j = 0 (south edge, -X), walk east -> west
		North.Add(FIntPoint(i, Res));         // j = Res (north edge), walk west -> east
		West.Add(FIntPoint(0, i));            // i = 0 (west edge, -Y), walk south -> north
		East.Add(FIntPoint(Res, Res - i));    // i = Res (east edge), walk north -> south
	}
	AddWall(South, FVector(-1, 0, 0));
	AddWall(North, FVector(1, 0, 0));
	AddWall(West, FVector(0, -1, 0));
	AddWall(East, FVector(0, 1, 0));
	// make every wall triangle face along its outward normal
	for (int32 t = 0; t + 2 < STris.Num(); t += 3)
	{
		const FVector& P0 = SV[STris[t]];
		const FVector& P1 = SV[STris[t + 1]];
		const FVector& P2 = SV[STris[t + 2]];
		// UE draws the front face of a triangle where (P1-P0)x(P2-P0) points AWAY from the viewer
		// (see GenerateBoxMesh in the ProceduralMeshComponent plugin: its top face gives a downward cross product)
		const FVector FaceN = FVector::CrossProduct(P1 - P0, P2 - P0);
		if (FVector::DotProduct(FaceN, SN[STris[t]]) > 0.0)
		{
			Swap(STris[t + 1], STris[t + 2]);
		}
	}
	TerrainMesh->CreateMeshSection_LinearColor(1, SV, STris, SN, SUV, SC, ST, false, true);
	if (TerrainMaterial)
	{
		TerrainMesh->SetMaterial(0, TerrainMaterial);
	}
	if (SideMaterial)
	{
		TerrainMesh->SetMaterial(1, SideMaterial);
	}

	// make sure the top surface faces up too (same rule as the walls)
	{
		const FVector P0 = Verts[Tris[0]], P1 = Verts[Tris[1]], P2 = Verts[Tris[2]];
		if (FVector::CrossProduct(P1 - P0, P2 - P0).Z > 0.0)
		{
			for (int32 t = 0; t + 2 < Tris.Num(); t += 3)
			{
				Swap(Tris[t + 1], Tris[t + 2]);
			}
			TerrainMesh->CreateMeshSection_LinearColor(0, Verts, Tris, Normals, UV, Colors, Tangents, false, true);
		}
	}

	// The sea: one flat sheet at sea level over the whole map block.
	{
		TArray<FVector> V4 = {FVector(-HalfSize, -HalfSize, 0), FVector(-HalfSize, HalfSize, 0), FVector(HalfSize, -HalfSize, 0), FVector(HalfSize, HalfSize, 0)};
		TArray<int32> T4 = {0, 1, 2, 1, 3, 2};
		if (FVector::CrossProduct(V4[T4[1]] - V4[T4[0]], V4[T4[2]] - V4[T4[0]]).Z > 0.0)
		{
			T4 = {0, 2, 1, 1, 2, 3};
		}
		TArray<FVector> N4 = {FVector::UpVector, FVector::UpVector, FVector::UpVector, FVector::UpVector};
		TArray<FVector2D> U4 = {FVector2D(0, 1), FVector2D(1, 1), FVector2D(0, 0), FVector2D(1, 0)};
		TArray<FLinearColor> C4 = {FLinearColor::White, FLinearColor::White, FLinearColor::White, FLinearColor::White};
		TArray<FProcMeshTangent> T4t = {FProcMeshTangent(0, 1, 0), FProcMeshTangent(0, 1, 0), FProcMeshTangent(0, 1, 0), FProcMeshTangent(0, 1, 0)};
		SeaMesh->CreateMeshSection_LinearColor(0, V4, T4, N4, U4, C4, T4t, false, false);
		SeaMesh->SetRelativeLocation(FVector(0, 0, 1.0));
		if (SeaMaterial)
		{
			SeaMesh->SetMaterial(0, SeaMaterial);
		}
	}

	// Remember the terrain heights for the fog (it floats just above the highest ground around it).
	FogMapPos.Reset();
	FogVerts.Reset();
	FogUV.Reset();
	FogTris.Reset();
	const int32 FR = FMath::Clamp(FogResolution, 16, 256);
	const int32 FV = FR + 1;
	const float Ext = 1.08f;
	TArray<float> FH;
	FH.SetNumZeroed(FV * FV);
	const int32 Reach = FMath::Max(2, FMath::RoundToInt(0.035f / (2.0f / Res)));
	for (int32 j = 0; j < FV; ++j)
	{
		for (int32 i = 0; i < FV; ++i)
		{
			const float N = Ext * (-1.0f + 2.0f * j / FR);
			const float E = Ext * (-1.0f + 2.0f * i / FR);
			const int32 GI = FMath::RoundToInt((E + 1.0f) * 0.5f * Res);
			const int32 GJ = FMath::RoundToInt((N + 1.0f) * 0.5f * Res);
			float M = 0.0f;
			for (int32 dj = -Reach; dj <= Reach; dj += 1)
			{
				for (int32 di = -Reach; di <= Reach; di += 1)
				{
					const int32 X = GI + di, Y = GJ + dj;
					if (X >= 0 && X <= Res && Y >= 0 && Y <= Res)
					{
						M = FMath::Max(M, Hs[Y * V + X]);
					}
				}
			}
			FH[j * FV + i] = M;
		}
	}
	// soften it (two box blurs)
	for (int32 Pass = 0; Pass < 2; ++Pass)
	{
		TArray<float> Tmp = FH;
		for (int32 j = 0; j < FV; ++j)
		{
			for (int32 i = 0; i < FV; ++i)
			{
				float S = 0.0f;
				int32 Cnt = 0;
				for (int32 dj = -2; dj <= 2; ++dj)
				{
					for (int32 di = -2; di <= 2; ++di)
					{
						const int32 X = i + di, Y = j + dj;
						if (X >= 0 && X < FV && Y >= 0 && Y < FV)
						{
							S += Tmp[Y * FV + X];
							++Cnt;
						}
					}
				}
				FH[j * FV + i] = FMath::Max(S / Cnt, Tmp[j * FV + i] * 0.85f);
			}
		}
	}
	for (int32 j = 0; j < FV; ++j)
	{
		for (int32 i = 0; i < FV; ++i)
		{
			const float N = Ext * (-1.0f + 2.0f * j / FR);
			const float E = Ext * (-1.0f + 2.0f * i / FR);
			FogMapPos.Add(FVector2D(N, E));
			FogVerts.Add(FVector(N * HalfSize, E * HalfSize, FH[j * FV + i] * HeightScale));
			FogUV.Add(FVector2D((E + Ext) / (2 * Ext), (Ext - N) / (2 * Ext)));
		}
	}
	for (int32 j = 0; j < FR; ++j)
	{
		for (int32 i = 0; i < FR; ++i)
		{
			const int32 A = j * FV + i, B = j * FV + i + 1, C = (j + 1) * FV + i, D = (j + 1) * FV + i + 1;
			FogTris.Append({A, C, B, B, C, D});
		}
	}
	if (FogTris.Num() >= 3)
	{
		const FVector P0 = FogVerts[FogTris[0]], P1 = FogVerts[FogTris[1]], P2 = FogVerts[FogTris[2]];
		if (FVector::CrossProduct(P1 - P0, P2 - P0).Z > 0.0)
		{
			for (int32 t = 0; t + 2 < FogTris.Num(); t += 3)
			{
				Swap(FogTris[t + 1], FogTris[t + 2]);
			}
		}
	}
}

void AGrifinikWorldMap::BuildTable()
{
	const float S = HalfSize * 14.0f;
	const float Zb = -0.62f * HeightScale - 152.0f;
	TArray<FVector> V4 = {FVector(-S, -S, Zb), FVector(-S, S, Zb), FVector(S, -S, Zb), FVector(S, S, Zb)};
	TArray<int32> T4 = {0, 1, 2, 1, 3, 2};
	if (FVector::CrossProduct(V4[T4[1]] - V4[T4[0]], V4[T4[2]] - V4[T4[0]]).Z > 0.0)
	{
		T4 = {0, 2, 1, 1, 2, 3};
	}
	TArray<FVector> N4 = {FVector::UpVector, FVector::UpVector, FVector::UpVector, FVector::UpVector};
	TArray<FVector2D> U4 = {FVector2D(0, 1), FVector2D(1, 1), FVector2D(0, 0), FVector2D(1, 0)};
	TArray<FLinearColor> C4 = {FLinearColor::White, FLinearColor::White, FLinearColor::White, FLinearColor::White};
	TArray<FProcMeshTangent> T4t = {FProcMeshTangent(0, 1, 0), FProcMeshTangent(0, 1, 0), FProcMeshTangent(0, 1, 0), FProcMeshTangent(0, 1, 0)};
	TableMesh->CreateMeshSection_LinearColor(0, V4, T4, N4, U4, C4, T4t, false, false);
	if (TableMaterial)
	{
		TableMesh->SetMaterial(0, TableMaterial);
	}
}

void AGrifinikWorldMap::BuildFog()
{
	// Two layers: a thick one close to the ground and a thinner one above it; each drifts its own way
	// (the drift is in M_MapFog). Their density is written into the vertex alpha by UpdateFogAlpha.
	TArray<FVector> Normals;
	TArray<FProcMeshTangent> Tangents;
	Normals.Init(FVector::UpVector, FogVerts.Num());
	Tangents.Init(FProcMeshTangent(0, 1, 0), FogVerts.Num());
	for (int32 Layer = 0; Layer < FogLayers; ++Layer)
	{
		TArray<FVector> Verts = FogVerts;
		const float Offset = Layer == 0 ? 160.0f : 430.0f;
		for (FVector& P : Verts)
		{
			P.Z += Offset;
		}
		TArray<FLinearColor> Colors;
		Colors.Init(FLinearColor((float)Layer, 0, 0, 1), FogVerts.Num());
		FogMesh->CreateMeshSection_LinearColor(Layer, Verts, FogTris, Normals, FogUV, Colors, Tangents, false, false);
		if (FogMaterial)
		{
			FogMesh->SetMaterial(Layer, FogMaterial);
		}
	}
}

float AGrifinikWorldMap::RevealAt(float North, float East) const
{
	float Clear = 0.0f;
	for (const FMapReveal& R : Reveals)
	{
		if (R.Amount <= 0.0f)
		{
			continue;
		}
		const float Ease = 1.0f - FMath::Pow(1.0f - FMath::Clamp(R.Amount, 0.0f, 1.0f), 3.0f);
		const float Rad = R.Radius * (1.0f + R.Boost) * (0.2f + 0.8f * Ease);
		const float D = (float)FVector2D::Distance(FVector2D(North, East), R.Center);
		Clear = FMath::Max(Clear, FMath::Min(1.0f, R.Amount * 2.5f) * (1.0f - SmoothStep(Rad * 0.45f, Rad, D)));
	}
	return Clear;
}

static float FogLayerBase(int32 Layer)
{
	return Layer == 0 ? 0.86f : 0.62f;
}

static float FogEdge(const FVector2D& P)
{
	const float E = FMath::Max(FMath::Abs(P.X), FMath::Abs(P.Y));
	return 1.0f - SmoothStep(1.0f, 1.075f, E);
}

void AGrifinikWorldMap::UpdateFogAlpha()
{
	if (!FogMesh || FogVerts.Num() == 0)
	{
		return;
	}
	TArray<FVector> Normals;
	TArray<FProcMeshTangent> Tangents;
	Normals.Init(FVector::UpVector, FogVerts.Num());
	Tangents.Init(FProcMeshTangent(0, 1, 0), FogVerts.Num());
	TArray<float> Clear;
	Clear.SetNumUninitialized(FogVerts.Num());
	for (int32 k = 0; k < FogVerts.Num(); ++k)
	{
		Clear[k] = RevealAt(FogMapPos[k].X, FogMapPos[k].Y);
	}
	for (int32 Layer = 0; Layer < FogLayers; ++Layer)
	{
		TArray<FVector> Verts = FogVerts;
		const float Offset = Layer == 0 ? 160.0f : 430.0f;
		TArray<FLinearColor> Colors;
		Colors.SetNumUninitialized(FogVerts.Num());
		for (int32 k = 0; k < FogVerts.Num(); ++k)
		{
			Verts[k].Z += Offset;
			const float A = FogLayerBase(Layer) * FogEdge(FogMapPos[k]) * (1.0f - Clear[k]);
			Colors[k] = FLinearColor((float)Layer, 0, 0, A);
		}
		FogMesh->UpdateMeshSection_LinearColor(Layer, Verts, Normals, FogUV, Colors, Tangents, false);
	}
	bFogDirty = false;
}

float AGrifinikWorldMap::GetFogDensityAt(const FVector2D& MapPos) const
{
	const float Clear = RevealAt(MapPos.X, MapPos.Y);
	float Through = 1.0f;
	for (int32 Layer = 0; Layer < FogLayers; ++Layer)
	{
		Through *= 1.0f - FogLayerBase(Layer) * FogEdge(MapPos) * (1.0f - Clear);
	}
	return 1.0f - Through;
}

FMapReveal* AGrifinikWorldMap::FindReveal(FName Location)
{
	return Reveals.FindByPredicate([Location](const FMapReveal& R) { return R.Location == Location; });
}

bool AGrifinikWorldMap::IsRevealAnimating() const
{
	for (const FMapReveal& R : Reveals)
	{
		if (!FMath::IsNearlyEqual(R.Amount, R.Target))
		{
			return true;
		}
	}
	return false;
}

void AGrifinikWorldMap::SetVisited(const TArray<FName>& Locations)
{
	if (!TerrainMesh)
	{
		BuildAll();
	}
	Reveals.Reset();
	for (const FMapMarker& M : TArray<FMapMarker>(Markers))
	{
		RemoveMarker(M.Location);
	}
	for (const FName& Id : Locations)
	{
		const FMapLocation* L = GrifinikWorld::FindLocation(Id);
		if (!L)
		{
			continue;
		}
		FMapReveal R;
		R.Location = Id;
		R.Center = L->MapPosition;
		R.Radius = L->RevealRadius;
		R.Amount = R.Target = 1.0f;
		Reveals.Add(R);
		AddMarker(Id, true);
	}
	bFogDirty = true;
	UpdateFogAlpha();
}

void AGrifinikWorldMap::RevealLocation(FName Location, float Seconds)
{
	const FMapLocation* L = GrifinikWorld::FindLocation(Location);
	if (!L)
	{
		return;
	}
	FMapReveal* R = FindReveal(Location);
	if (!R)
	{
		FMapReveal New;
		New.Location = Location;
		New.Center = L->MapPosition;
		New.Radius = L->RevealRadius;
		New.Amount = 0.0f;
		R = &Reveals.Add_GetRef(New);
	}
	R->Target = 1.0f;
	R->Speed = 1.0f / FMath::Max(Seconds, 0.05f);
	AddMarker(Location, false);
}

void AGrifinikWorldMap::ForgetLocation(FName Location, float Seconds)
{
	if (FMapReveal* R = FindReveal(Location))
	{
		R->Target = 0.0f;
		R->Speed = 1.0f / FMath::Max(Seconds, 0.05f);
	}
	RemoveMarker(Location);
	if (LastLocation == Location)
	{
		LastLocation = NAME_None;
	}
}

void AGrifinikWorldMap::SetLastLocation(FName Location)
{
	LastLocation = Location;
	for (FMapMarker& M : Markers)
	{
		if (M.PingMID)
		{
			M.PingMID->SetScalarParameterValue(TEXT("Intensity"), 0.0f);
		}
		if (M.RingMID)
		{
			M.RingMID->SetScalarParameterValue(TEXT("Pulse"), M.Location == Location ? 1.0f : 0.0f);
		}
	}
}

bool AGrifinikWorldMap::GetLabelAnchor(FName Location, FVector& OutWorld) const
{
	for (const FMapMarker& M : Markers)
	{
		if (M.Location == Location && M.Ring)
		{
			OutWorld = M.Ring->GetComponentLocation() + FVector(0, 0, 40.0);   // the name goes beside the ring
			return true;
		}
	}
	return false;
}

TArray<FName> AGrifinikWorldMap::GetMarkerLocations() const
{
	TArray<FName> Out;
	for (const FMapMarker& M : Markers)
	{
		Out.Add(M.Location);
	}
	return Out;
}

void AGrifinikWorldMap::AddMarker(FName Location, bool bInstant)
{
	for (const FMapMarker& M : Markers)
	{
		if (M.Location == Location)
		{
			return;
		}
	}
	const FMapLocation* L = GrifinikWorld::FindLocation(Location);
	if (!L)
	{
		return;
	}
	// the marker floats just above the highest ground under the ring (a bit past its outer edge, so a slope
	// never cuts into it)
	float Top = 0.0f;
	const float RingR = 280.0f / HalfSize;
	for (int32 k = 0; k < 36; ++k)
	{
		const float A = k * 2.0f * PI / 36.0f;
		for (float Rr : {0.0f, 0.35f, 0.7f, 1.0f})
		{
			Top = FMath::Max(Top, HeightAt(L->MapPosition.X + FMath::Cos(A) * RingR * Rr, L->MapPosition.Y + FMath::Sin(A) * RingR * Rr));
		}
	}
	const FVector Base(L->MapPosition.X * HalfSize, L->MapPosition.Y * HalfSize, Top * HeightScale + 30.0f);

	FMapMarker M;
	M.Location = Location;
	const FString Tag = Location.ToString();
	M.Ring = MakeMesh(*FString::Printf(TEXT("MarkerRing_%s"), *Tag), 10);
	M.Ping = MakeMesh(*FString::Printf(TEXT("MarkerPing_%s"), *Tag), 10);
	M.Beam = MakeMesh(*FString::Printf(TEXT("MarkerBeam_%s"), *Tag), 11);
	for (UProceduralMeshComponent* C : {M.Ring.Get(), M.Ping.Get(), M.Beam.Get()})
	{
		C->SetRelativeLocation(Base);
		C->SetCastShadow(false);
	}

	auto Annulus = [](UProceduralMeshComponent* C, int32 Section, float R0, float R1, float A0, float A1)
	{
		const int32 Seg = 72;
		TArray<FVector> V;
		TArray<int32> T;
		TArray<FVector> N;
		TArray<FVector2D> U;
		TArray<FLinearColor> Col;
		TArray<FProcMeshTangent> Tg;
		for (int32 s = 0; s <= Seg; ++s)
		{
			const float A = s * 2.0f * PI / Seg;
			const FVector Dir(FMath::Cos(A), FMath::Sin(A), 0);
			V.Add(Dir * R0);
			V.Add(Dir * R1);
			for (int32 k = 0; k < 2; ++k)
			{
				N.Add(FVector::UpVector);
				Tg.Add(FProcMeshTangent(0, 1, 0));
				U.Add(FVector2D((float)s / Seg, (float)k));
			}
			Col.Add(FLinearColor(1, 1, 1, A0));
			Col.Add(FLinearColor(1, 1, 1, A1));
		}
		for (int32 s = 0; s < Seg; ++s)
		{
			const int32 A = s * 2, B = A + 1, Cc = A + 2, D = A + 3;
			T.Append({A, B, Cc, Cc, B, D});
		}
		for (int32 t = 0; t + 2 < T.Num(); t += 3)
		{
			if (FVector::CrossProduct(V[T[t + 1]] - V[T[t]], V[T[t + 2]] - V[T[t]]).Z > 0.0)
			{
				Swap(T[t + 1], T[t + 2]);
			}
		}
		C->CreateMeshSection_LinearColor(Section, V, T, N, U, Col, Tg, false, false);
	};
	// ring: a thin bright ring with a soft glow on the ground inside it
	Annulus(M.Ring, 0, 168.0f, 196.0f, 1.0f, 1.0f);
	Annulus(M.Ring, 1, 0.0f, 420.0f, 0.07f, 0.0f);
	Annulus(M.Ring, 2, 196.0f, 236.0f, 0.22f, 0.0f);
	Annulus(M.Ping, 0, 186.0f, 204.0f, 1.0f, 1.0f);

	// beam: a thin vertical shaft of light that fades out upward, inside a wider faint one
	{
		auto Prism = [](UProceduralMeshComponent* C, int32 Section, float R, float H, float A0)
		{
			const int32 Sides = 10;
			TArray<FVector> V;
			TArray<int32> T;
			TArray<FVector> N;
			TArray<FVector2D> U;
			TArray<FLinearColor> Col;
			TArray<FProcMeshTangent> Tg;
			for (int32 s = 0; s <= Sides; ++s)
			{
				const float A = s * 2.0f * PI / Sides;
				const FVector Dir(FMath::Cos(A), FMath::Sin(A), 0);
				V.Add(Dir * R);
				V.Add(Dir * R * 0.6f + FVector(0, 0, H));
				for (int32 k = 0; k < 2; ++k)
				{
					N.Add(Dir);
					Tg.Add(FProcMeshTangent(FVector(-Dir.Y, Dir.X, 0), false));
					U.Add(FVector2D((float)s / Sides, (float)k));
				}
				Col.Add(FLinearColor(1, 1, 1, A0));
				Col.Add(FLinearColor(1, 1, 1, 0.0f));
			}
			for (int32 s = 0; s < Sides; ++s)
			{
				const int32 A = s * 2, B = A + 1, Cc = A + 2, D = A + 3;
				// both windings: the beam is seen from every side
				T.Append({A, B, Cc, Cc, B, D, A, Cc, B, Cc, D, B});
			}
			C->CreateMeshSection_LinearColor(Section, V, T, N, U, Col, Tg, false, false);
		};
		Prism(M.Beam, 0, 7.0f, 1500.0f, 0.8f);
		Prism(M.Beam, 1, 30.0f, 1100.0f, 0.12f);
	}

	if (MarkerMaterial)
	{
		M.RingMID = UMaterialInstanceDynamic::Create(MarkerMaterial, this);
		M.PingMID = UMaterialInstanceDynamic::Create(MarkerMaterial, this);
		M.BeamMID = UMaterialInstanceDynamic::Create(MarkerMaterial, this);
		for (UMaterialInstanceDynamic* Mid : {M.RingMID.Get(), M.PingMID.Get(), M.BeamMID.Get()})
		{
			Mid->SetVectorParameterValue(TEXT("Color"), MarkerColor);
			Mid->SetScalarParameterValue(TEXT("Intensity"), 0.0f);
			Mid->SetScalarParameterValue(TEXT("Pulse"), 0.0f);
		}
		for (int32 s = 0; s < 3; ++s)
		{
			M.Ring->SetMaterial(s, M.RingMID);
		}
		M.Ping->SetMaterial(0, M.PingMID);
		M.Beam->SetMaterial(0, M.BeamMID);
		M.Beam->SetMaterial(1, M.BeamMID);
	}
	M.Appear = bInstant ? 1.0f : 0.0f;
	Markers.Add(M);
	if (LastLocation == Location)
	{
		SetLastLocation(Location);
	}
}

void AGrifinikWorldMap::RemoveMarker(FName Location)
{
	for (int32 i = Markers.Num() - 1; i >= 0; --i)
	{
		if (Markers[i].Location == Location)
		{
			for (UProceduralMeshComponent* C : {Markers[i].Ring.Get(), Markers[i].Ping.Get(), Markers[i].Beam.Get()})
			{
				if (C)
				{
					C->DestroyComponent();
				}
			}
			Markers.RemoveAt(i);
		}
	}
}

void AGrifinikWorldMap::BuildRoute(FName From, FName To)
{
	const FMapLocation* L = GrifinikWorld::FindLocation(From);
	const FMapLocation* LT = To.IsNone() ? nullptr : GrifinikWorld::FindLocation(To);
	if (!L || !RouteMesh)
	{
		return;
	}
	const FVector2D P0 = L->MapPosition;
	TArray<FVector2D> Ctrl;
	if (LT)
	{
		// from one place to the other in a gentle arc, ending just outside the other place's marker ring
		const FVector2D P1 = LT->MapPosition;
		const FVector2D D = P1 - P0;
		const FVector2D Dir = D.GetSafeNormal();
		const FVector2D Perp(-Dir.Y, Dir.X);
		const double Bend = 0.13 * D.Size();
		Ctrl = {P0 - Dir * 0.06, P0, P0 + D * 0.33 + Perp * Bend, P0 + D * 0.67 + Perp * Bend, P1, P1 + Dir * 0.06};
	}
	else
	{
		// From the place, east over the coast and out over the open sea, curving a little, into the fog.
		Ctrl = {P0 - FVector2D(-0.02, -0.06), P0, P0 + FVector2D(0.07, 0.20), P0 + FVector2D(0.04, 0.45),
			P0 + FVector2D(-0.09, 0.70), P0 + FVector2D(-0.20, 0.92), P0 + FVector2D(-0.26, 1.05)};
	}
	auto Spline = [&Ctrl](float T)
	{
		const int32 NSeg = Ctrl.Num() - 3;
		const float S = FMath::Clamp(T, 0.0f, 1.0f) * NSeg;
		const int32 I = FMath::Min((int32)S, NSeg - 1);
		const float U = S - I;
		const FVector2D A = Ctrl[I], B = Ctrl[I + 1], C = Ctrl[I + 2], D = Ctrl[I + 3];
		return 0.5 * ((2.0 * B) + (-A + C) * U + (2.0 * A - 5.0 * B + 4.0 * C - D) * U * U + (-A + 3.0 * B - 3.0 * C + D) * U * U * U);
	};
	// sample the curve
	const int32 Samples = 600;
	TArray<FVector> Pts;
	TArray<float> Along;
	float Total = 0.0f;
	for (int32 s = 0; s <= Samples; ++s)
	{
		const FVector2D M = Spline((float)s / Samples);
		const float H = FMath::Max(HeightAt(M.X, M.Y), 0.0f);
		FVector P(M.X * HalfSize, M.Y * HalfSize, H * HeightScale + 140.0f);
		if (s > 0)
		{
			Total += (float)FVector::Dist2D(P, Pts.Last());
		}
		Pts.Add(P);
		Along.Add(Total);
	}
	// smooth the height so the line glides over the hills
	for (int32 Pass = 0; Pass < 6; ++Pass)
	{
		TArray<FVector> Tmp = Pts;
		for (int32 s = 1; s < Pts.Num() - 1; ++s)
		{
			Pts[s].Z = FMath::Max(Tmp[s].Z, (Tmp[s - 1].Z + Tmp[s].Z + Tmp[s + 1].Z) / 3.0f);
		}
	}
	TArray<FVector> V;
	TArray<int32> T;
	TArray<FVector> N;
	TArray<FVector2D> U;
	TArray<FLinearColor> Col;
	TArray<FProcMeshTangent> Tg;
	const float Dash = 190.0f, Gap = 150.0f, Width = 30.0f;
	auto At = [&](float D)
	{
		int32 k = 1;
		while (k < Along.Num() - 1 && Along[k] < D)
		{
			++k;
		}
		const float A = (D - Along[k - 1]) / FMath::Max(Along[k] - Along[k - 1], 1.0f);
		return FMath::Lerp(Pts[k - 1], Pts[k], FMath::Clamp(A, 0.0f, 1.0f));
	};
	const float StartD = 260.0f;   // start just outside the marker ring
	const float EndD = LT ? Total - 260.0f : Total;   // (and end outside the other place's ring)
	for (float D = StartD; D + Dash < EndD; D += Dash + Gap)
	{
		const FVector A = At(D), B = At(D + Dash);
		const FVector Dir = (B - A).GetSafeNormal2D();
		const FVector Side = FVector(-Dir.Y, Dir.X, 0) * Width * 0.5f;
		const int32 Start = V.Num();
		V.Append({A - Side, A + Side, B - Side, B + Side});
		const float TA = D / Total, TB = (D + Dash) / Total;
		// out into the fog the line fades away; between two places it stays (just a little fainter in the middle)
		const float FadeA = LT ? 1.0f - 0.25f * FMath::Sin(PI * TA) : 1.0f - SmoothStep(0.30f, 0.95f, TA);
		const float FadeB = LT ? 1.0f - 0.25f * FMath::Sin(PI * TB) : 1.0f - SmoothStep(0.30f, 0.95f, TB);
		for (int32 k = 0; k < 4; ++k)
		{
			N.Add(FVector::UpVector);
			Tg.Add(FProcMeshTangent(Dir, false));
		}
		U.Append({FVector2D(TA, 0), FVector2D(TA, 1), FVector2D(TB, 0), FVector2D(TB, 1)});
		Col.Append({FLinearColor(1, 1, 1, FadeA), FLinearColor(1, 1, 1, FadeA), FLinearColor(1, 1, 1, FadeB), FLinearColor(1, 1, 1, FadeB)});
		TArray<int32> Q = {Start, Start + 1, Start + 2, Start + 2, Start + 1, Start + 3};
		for (int32 t = 0; t < 6; t += 3)
		{
			if (FVector::CrossProduct(V[Q[t + 1]] - V[Q[t]], V[Q[t + 2]] - V[Q[t]]).Z > 0.0)
			{
				Swap(Q[t + 1], Q[t + 2]);
			}
		}
		T.Append(Q);
	}
	RouteMesh->CreateMeshSection_LinearColor(0, V, T, N, U, Col, Tg, false, false);
	if (RouteMaterial)
	{
		RouteMID = UMaterialInstanceDynamic::Create(RouteMaterial, this);
		RouteMID->SetScalarParameterValue(TEXT("Reveal"), 0.0f);
		RouteMesh->SetMaterial(0, RouteMID);
	}
	RouteMesh->SetVisibility(true);
}

void AGrifinikWorldMap::ShowRoute(FName From, float Seconds)
{
	BuildRoute(From);
	RouteReveal = 0.0f;
	RouteSpeed = 1.0f / FMath::Max(Seconds, 0.05f);
	RouteFade = 1.0f;
	RouteFadeSpeed = 0.0f;
	if (RouteMID)
	{
		RouteMID->SetScalarParameterValue(TEXT("Fade"), 1.0f);
	}
}

void AGrifinikWorldMap::ShowRouteBetween(FName From, FName To, float Seconds)
{
	BuildRoute(From, To);
	RouteReveal = 0.0f;
	RouteSpeed = 1.0f / FMath::Max(Seconds, 0.05f);
	RouteFade = 1.0f;
	RouteFadeSpeed = 0.0f;
	if (RouteMID)
	{
		RouteMID->SetScalarParameterValue(TEXT("Fade"), 1.0f);
	}
}

void AGrifinikWorldMap::FadeOutRoute(float Seconds)
{
	if (RouteReveal >= 0.0f)
	{
		RouteFadeSpeed = 1.0f / FMath::Max(Seconds, 0.05f);
	}
}

void AGrifinikWorldMap::SetRevealBoost(FName Location, float Boost)
{
	if (FMapReveal* R = FindReveal(Location))
	{
		R->BoostTarget = Boost;
	}
}

void AGrifinikWorldMap::HideRoute()
{
	RouteReveal = -1.0f;
	RouteFade = 1.0f;
	RouteFadeSpeed = 0.0f;
	if (RouteMesh)
	{
		RouteMesh->ClearAllMeshSections();
		RouteMesh->SetVisibility(false);
	}
}

bool AGrifinikWorldMap::IsRouteVisible() const
{
	return RouteReveal >= 0.0f && RouteMesh && RouteMesh->GetNumSections() > 0;
}

void AGrifinikWorldMap::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	Clock += DeltaSeconds;

	bool bChanged = false;
	for (FMapReveal& R : Reveals)
	{
		if (!FMath::IsNearlyEqual(R.Amount, R.Target))
		{
			R.Amount = FMath::FInterpConstantTo(R.Amount, R.Target, DeltaSeconds, R.Speed);
			bChanged = true;
		}
	}
	for (FMapReveal& R : Reveals)
	{
		if (!FMath::IsNearlyEqual(R.Boost, R.BoostTarget))
		{
			R.Boost = FMath::FInterpConstantTo(R.Boost, R.BoostTarget, DeltaSeconds, 0.45f);
			bChanged = true;
		}
	}
	if (bChanged || bFogDirty)
	{
		UpdateFogAlpha();
	}
	if (RouteFadeSpeed > 0.0f)
	{
		RouteFade -= DeltaSeconds * RouteFadeSpeed;
		if (RouteMID)
		{
			RouteMID->SetScalarParameterValue(TEXT("Fade"), FMath::Max(RouteFade, 0.0f));
		}
		if (RouteFade <= 0.0f)
		{
			HideRoute();
		}
	}

	for (FMapMarker& M : Markers)
	{
		M.Appear = FMath::Min(1.0f, M.Appear + DeltaSeconds / 1.2f);
		const float A = M.Appear * M.Appear * (3.0f - 2.0f * M.Appear);
		if (M.RingMID)
		{
			M.RingMID->SetScalarParameterValue(TEXT("Intensity"), 2.6f * A);
		}
		if (M.BeamMID)
		{
			M.BeamMID->SetScalarParameterValue(TEXT("Intensity"), 2.2f * A);
		}
		if (M.Ping && M.PingMID)
		{
			if (M.Location == LastLocation)
			{
				// a slow "sonar" ping spreading out from the last place you were
				const float Phase = FMath::Fmod(Clock / 2.4f, 1.0f);
				const float S = 1.0f + 1.8f * (1.0f - FMath::Pow(1.0f - Phase, 2.0f));
				M.Ping->SetRelativeScale3D(FVector(S, S, 1.0f));
				M.PingMID->SetScalarParameterValue(TEXT("Intensity"), 1.8f * A * FMath::Square(1.0f - Phase));
				M.Ping->SetVisibility(true);
			}
			else
			{
				M.Ping->SetVisibility(false);
			}
		}
	}

	if (RouteReveal >= 0.0f && RouteReveal < 1.0f)
	{
		RouteReveal = FMath::Min(1.0f, RouteReveal + DeltaSeconds * RouteSpeed);
		if (RouteMID)
		{
			const float E = 1.0f - FMath::Pow(1.0f - RouteReveal, 2.0f);
			RouteMID->SetScalarParameterValue(TEXT("Reveal"), E * 1.02f);
		}
	}
}
