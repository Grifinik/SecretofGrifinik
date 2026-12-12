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
			// The faction's platform: alone on the open sea, east of the coast (away from the islands).
			FMapLocation Offshore;
			Offshore.Id = TEXT("offshore");
			Offshore.Name = TEXT("The Offshore Platform");
			Offshore.MapPosition = FVector2D(0.20, 0.76);
			Offshore.RevealRadius = 0.13f;
			T.Add(Offshore);
			// The abandoned city: on the river bank, where the southern river reaches the coast.
			FMapLocation City;
			City.Id = TEXT("city");
			City.Name = TEXT("The Abandoned City");
			City.MapPosition = FVector2D(-0.34, 0.31);
			City.RevealRadius = 0.16f;
			T.Add(City);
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
			Breakout.NextLocation = TEXT("offshore");
			Breakout.NextMission = TEXT("offshore");
			T.Add(Breakout);

			FGrifinikMission Offshore;
			Offshore.Id = TEXT("offshore");
			Offshore.Title = TEXT("The Assignment");
			Offshore.MapPath = TEXT("/Game/Offshore/Maps/L_Offshore");
			Offshore.EndLocation = TEXT("offshore");
			Offshore.EndLine = TEXT("You flew out with your new squad...");
			Offshore.EndLine2 = TEXT("To be continued");
			Offshore.EndTitle = TEXT("Flying out with your squad");
			Offshore.NextLocation = TEXT("city");
			Offshore.EndTeaserMap = TEXT("/Game/Offshore/Maps/L_CityTeaser");
			T.Add(Offshore);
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
			auto Add = [&T](const TCHAR* Mission, const TCHAR* Location, const TCHAR* Id, const TCHAR* Title, int32 Code)
			{
				FGrifinikCheckpoint C;
				C.Mission = Mission;
				C.Id = Id;
				C.Title = Title;
				C.Location = Location;
				C.StartCode = Code;
				T.Add(C);
			};
			// Mission 1 (the first one listed is where a New Game starts)
			Add(TEXT("breakout"), TEXT("facility"), TEXT("night_shift"), TEXT("Night shift"), 0);
			Add(TEXT("breakout"), TEXT("facility"), TEXT("girls_room"), TEXT("Subject G's room"), 2);
			Add(TEXT("breakout"), TEXT("facility"), TEXT("after_chase"), TEXT("The staff lobby"), 1);
			// Mission 2: its Story Director's Debug Start codes are 0 = the helipad, 1 = the command hall,
			// 2 = the armory, 3 = the hangar (the squad), 4 = walking to the helicopter
			Add(TEXT("offshore"), TEXT("offshore"), TEXT("arrival"), TEXT("The helipad"), 0);
			Add(TEXT("offshore"), TEXT("offshore"), TEXT("villain_room"), TEXT("The command hall"), 1);
			Add(TEXT("offshore"), TEXT("offshore"), TEXT("armory"), TEXT("The armory"), 2);
			Add(TEXT("offshore"), TEXT("offshore"), TEXT("squad"), TEXT("The hangar"), 3);
			Add(TEXT("offshore"), TEXT("offshore"), TEXT("helicopter"), TEXT("The flight deck"), 4);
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
