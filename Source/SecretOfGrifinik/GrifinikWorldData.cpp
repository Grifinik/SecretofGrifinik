#include "GrifinikWorldData.h"

namespace GrifinikWorld
{
	FName FirstMission()
	{
		return TEXT("breakout");
	}

	const TCHAR* MenuMapPath()
	{
		return TEXT("/Game/Menu/Maps/L_MainMenu");
	}

	const TArray<FMapLocation>& Locations()
	{
		static const TArray<FMapLocation> Table = []
		{
			TArray<FMapLocation> T;
			// The facility: remote mountains and forest a little inland from the east coast.
			// (AGrifinikWorldMap's height function keeps this spot on land; the menu test checks it.)
			FMapLocation Facility;
			Facility.Id = TEXT("facility");
			Facility.Name = TEXT("The Facility");
			Facility.MapPosition = FVector2D(0.16, 0.30);
			Facility.RevealRadius = 0.21f;
			T.Add(Facility);
			return T;
		}();
		return Table;
	}

	const FMapLocation* FindLocation(FName Id)
	{
		return Locations().FindByPredicate([Id](const FMapLocation& L) { return L.Id == Id; });
	}

	const TArray<FGrifinikMission>& Missions()
	{
		static const TArray<FGrifinikMission> Table = []
		{
			TArray<FGrifinikMission> T;
			FGrifinikMission Breakout;
			Breakout.Id = TEXT("breakout");
			Breakout.Title = TEXT("The Breakout");
			Breakout.MapPath = TEXT("/Game/Breakout/Maps/L_Breakout");
			Breakout.EndLocation = TEXT("facility");
			Breakout.EndLine = TEXT("You left in the helicopter...");
			Breakout.EndLine2 = TEXT("To be continued");
			Breakout.EndTitle = TEXT("You left in the helicopter");
			T.Add(Breakout);
			return T;
		}();
		return Table;
	}

	const FGrifinikMission* FindMission(FName Id)
	{
		return Missions().FindByPredicate([Id](const FGrifinikMission& M) { return M.Id == Id; });
	}

	const TArray<FGrifinikCheckpoint>& Checkpoints()
	{
		// StartCode is the Story Director's Debug Start: 0 = the normal start, 1 = at the phone call after
		// the chase (DebugSkip), 2 = locked in with the girl (DebugRoom).
		static const TArray<FGrifinikCheckpoint> Table = []
		{
			TArray<FGrifinikCheckpoint> T;
			auto Add = [&T](const TCHAR* Id, const TCHAR* Title, int32 Code)
			{
				FGrifinikCheckpoint C;
				C.Mission = TEXT("breakout");
				C.Id = Id;
				C.Title = Title;
				C.Location = TEXT("facility");
				C.StartCode = Code;
				T.Add(C);
			};
			Add(TEXT("night_shift"), TEXT("Night shift"), 0);
			Add(TEXT("girls_room"), TEXT("Subject G's room"), 2);
			Add(TEXT("after_chase"), TEXT("The staff lobby"), 1);
			return T;
		}();
		return Table;
	}

	const FGrifinikCheckpoint* FindCheckpoint(FName Mission, FName Id)
	{
		return Checkpoints().FindByPredicate([Mission, Id](const FGrifinikCheckpoint& C) { return C.Mission == Mission && C.Id == Id; });
	}

	const FGrifinikCheckpoint* FirstCheckpoint(FName Mission)
	{
		return Checkpoints().FindByPredicate([Mission](const FGrifinikCheckpoint& C) { return C.Mission == Mission; });
	}
}
