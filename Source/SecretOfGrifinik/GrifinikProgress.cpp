#include "GrifinikProgress.h"

#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "GrifinikWorldData.h"
#include "Kismet/GameplayStatics.h"
#include "SecretOfGrifinik.h"

const FString UGrifinikProgressSubsystem::SlotName = TEXT("Progress");

UGrifinikProgressSubsystem* UGrifinikProgressSubsystem::Get(const UObject* WorldContextObject)
{
	const UWorld* World = GEngine ? GEngine->GetWorldFromContextObject(WorldContextObject, EGetWorldErrorMode::ReturnNull) : nullptr;
	const UGameInstance* GI = World ? World->GetGameInstance() : nullptr;
	return GI ? GI->GetSubsystem<UGrifinikProgressSubsystem>() : nullptr;
}

void UGrifinikProgressSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	LoadProgress();
}

void UGrifinikProgressSubsystem::LoadProgress()
{
	Progress = nullptr;
	if (UGameplayStatics::DoesSaveGameExist(SlotName, 0))
	{
		Progress = Cast<UGrifinikProgressSave>(UGameplayStatics::LoadGameFromSlot(SlotName, 0));
	}
	if (!Progress)
	{
		Progress = Cast<UGrifinikProgressSave>(UGameplayStatics::CreateSaveGameObject(UGrifinikProgressSave::StaticClass()));
	}
	// a save from before the story went on (a finished mission that now has a next one): move it on
	if (Progress->bHasGame && Progress->bMissionComplete)
	{
		const FGrifinikMission* M = GrifinikWorld::FindMission(Progress->MissionId);
		if (M && !M->NextMission.IsNone() && GrifinikWorld::FirstCheckpoint(M->NextMission))
		{
			AdvancePast(Progress->MissionId);
			SaveProgress();
			UE_LOG(LogGrifinik, Log, TEXT("Old save moved on past %s"), *M->Id.ToString());
		}
	}
}

void UGrifinikProgressSubsystem::SaveProgress()
{
	if (Progress)
	{
		Progress->SavedAt = FDateTime::Now();
		UGameplayStatics::SaveGameToSlot(Progress, SlotName, 0);
	}
}

void UGrifinikProgressSubsystem::ReachCheckpoint(FName Mission, FName Checkpoint)
{
	const FGrifinikCheckpoint* Def = GrifinikWorld::FindCheckpoint(Mission, Checkpoint);
	if (!Def || !Progress)
	{
		UE_LOG(LogGrifinik, Warning, TEXT("ReachCheckpoint: unknown checkpoint %s / %s"), *Mission.ToString(), *Checkpoint.ToString());
		return;
	}
	Progress->bHasGame = true;
	Progress->MissionId = Mission;
	Progress->CheckpointId = Checkpoint;
	Progress->CheckpointTitle = Def->Title;
	Progress->LocationId = Def->Location;
	Progress->VisitedLocations.AddUnique(Def->Location);
	Progress->bMissionComplete = false;
	SaveProgress();
	UE_LOG(LogGrifinik, Log, TEXT("Checkpoint reached: %s / %s"), *Mission.ToString(), *Checkpoint.ToString());
}

void UGrifinikProgressSubsystem::MarkMissionComplete(FName Mission)
{
	if (!GrifinikWorld::FindMission(Mission) || !Progress)
	{
		UE_LOG(LogGrifinik, Warning, TEXT("MarkMissionComplete: unknown mission %s"), *Mission.ToString());
		return;
	}
	AdvancePast(Mission);
	SaveProgress();
	UE_LOG(LogGrifinik, Log, TEXT("Mission complete: %s (now %s / %s)"), *Mission.ToString(), *Progress->MissionId.ToString(),
		*Progress->CheckpointId.ToString());
}

void UGrifinikProgressSubsystem::AdvancePast(FName Mission)
{
	const FGrifinikMission* Def = GrifinikWorld::FindMission(Mission);
	if (!Def || !Progress)
	{
		return;
	}
	Progress->bHasGame = true;
	Progress->CompletedMissions.AddUnique(Mission);
	Progress->VisitedLocations.AddUnique(Def->EndLocation);

	// the map shows the flight to where the story goes next, and the fog clears there
	const bool bNextPlace = GrifinikWorld::FindLocation(Def->NextLocation) != nullptr;
	Progress->bPendingReveal = bNextPlace;
	Progress->RevealFrom = bNextPlace ? Def->EndLocation : NAME_None;
	Progress->RevealTo = bNextPlace ? Def->NextLocation : NAME_None;
	if (bNextPlace)
	{
		Progress->VisitedLocations.AddUnique(Def->NextLocation);
	}

	const FGrifinikCheckpoint* First = Def->NextMission.IsNone() ? nullptr : GrifinikWorld::FirstCheckpoint(Def->NextMission);
	if (First)
	{
		// the story goes on: Continue starts the next mission from its beginning
		Progress->MissionId = Def->NextMission;
		Progress->CheckpointId = First->Id;
		Progress->CheckpointTitle = First->Title;
		Progress->LocationId = First->Location;
		Progress->bMissionComplete = false;
	}
	else
	{
		// the story so far ends here: Continue shows "To be continued" at the new place
		Progress->MissionId = Mission;
		Progress->CheckpointId = TEXT("complete");
		Progress->CheckpointTitle = Def->EndTitle;
		Progress->LocationId = bNextPlace ? Def->NextLocation : Def->EndLocation;
		Progress->bMissionComplete = true;
	}
}

void UGrifinikProgressSubsystem::SetStoryFlag(FName Flag, bool bSet)
{
	if (!Progress || Flag.IsNone())
	{
		return;
	}
	if (bSet)
	{
		Progress->StoryFlags.AddUnique(Flag);
	}
	else
	{
		Progress->StoryFlags.Remove(Flag);
	}
	SaveProgress();
}

void UGrifinikProgressSubsystem::ClearPendingReveal()
{
	if (Progress && Progress->bPendingReveal)
	{
		Progress->bPendingReveal = false;
		SaveProgress();
	}
}

void UGrifinikProgressSubsystem::ResetProgress()
{
	if (UGameplayStatics::DoesSaveGameExist(SlotName, 0))
	{
		UGameplayStatics::DeleteGameInSlot(SlotName, 0);
	}
	Progress = Cast<UGrifinikProgressSave>(UGameplayStatics::CreateSaveGameObject(UGrifinikProgressSave::StaticClass()));
}

void UGrifinikProgressSubsystem::RequestStart(int32 StartCode)
{
	bHasRequestedStart = true;
	RequestedStart = StartCode;
}

int32 UGrifinikProgressSubsystem::ConsumeRequestedStart()
{
	const int32 Code = bHasRequestedStart ? RequestedStart : 0;
	bHasRequestedStart = false;
	RequestedStart = 0;
	return Code;
}

bool UGrifinikProgressSubsystem::ConsumeReturnToMap()
{
	const bool b = bReturnToMap;
	bReturnToMap = false;
	return b;
}

bool UGrifinikProgressSubsystem::ConsumeFadeIn()
{
	const bool b = bFadeInOnNextLevel;
	bFadeInOnNextLevel = false;
	return b;
}

// ---------------------------------------------------------------------------------------------------------------

void UGrifinikProgressLibrary::ReachCheckpoint(const UObject* WorldContextObject, FName Mission, FName Checkpoint)
{
	if (UGrifinikProgressSubsystem* S = UGrifinikProgressSubsystem::Get(WorldContextObject))
	{
		S->ReachCheckpoint(Mission, Checkpoint);
	}
}

void UGrifinikProgressLibrary::MarkMissionComplete(const UObject* WorldContextObject, FName Mission)
{
	if (UGrifinikProgressSubsystem* S = UGrifinikProgressSubsystem::Get(WorldContextObject))
	{
		S->MarkMissionComplete(Mission);
	}
}

int32 UGrifinikProgressLibrary::GetRequestedStart(const UObject* WorldContextObject)
{
	UGrifinikProgressSubsystem* S = UGrifinikProgressSubsystem::Get(WorldContextObject);
	return S ? S->ConsumeRequestedStart() : 0;
}

bool UGrifinikProgressLibrary::HasSavedGame(const UObject* WorldContextObject)
{
	const UGrifinikProgressSubsystem* S = UGrifinikProgressSubsystem::Get(WorldContextObject);
	return S && S->HasGame();
}

bool UGrifinikProgressLibrary::GetProgressSummary(const UObject* WorldContextObject, FName& Mission, FName& Checkpoint,
	FString& CheckpointTitle, FName& Location, TArray<FName>& Visited, bool& bMissionComplete)
{
	Mission = NAME_None;
	Checkpoint = NAME_None;
	CheckpointTitle.Reset();
	Location = NAME_None;
	Visited.Reset();
	bMissionComplete = false;
	const UGrifinikProgressSubsystem* S = UGrifinikProgressSubsystem::Get(WorldContextObject);
	const UGrifinikProgressSave* P = S ? S->GetProgress() : nullptr;
	if (!P)
	{
		return false;
	}
	Mission = P->MissionId;
	Checkpoint = P->CheckpointId;
	CheckpointTitle = P->CheckpointTitle;
	Location = P->LocationId;
	Visited = P->VisitedLocations;
	bMissionComplete = P->bMissionComplete;
	return P->bHasGame;
}

void UGrifinikProgressLibrary::ResetProgress(const UObject* WorldContextObject)
{
	if (UGrifinikProgressSubsystem* S = UGrifinikProgressSubsystem::Get(WorldContextObject))
	{
		S->ResetProgress();
	}
}

void UGrifinikProgressLibrary::ReloadProgress(const UObject* WorldContextObject)
{
	if (UGrifinikProgressSubsystem* S = UGrifinikProgressSubsystem::Get(WorldContextObject))
	{
		S->LoadProgress();
	}
}

void UGrifinikProgressLibrary::SetStoryFlag(const UObject* WorldContextObject, FName Flag, bool bSet)
{
	if (UGrifinikProgressSubsystem* S = UGrifinikProgressSubsystem::Get(WorldContextObject))
	{
		S->SetStoryFlag(Flag, bSet);
	}
}

bool UGrifinikProgressLibrary::HasStoryFlag(const UObject* WorldContextObject, FName Flag)
{
	const UGrifinikProgressSubsystem* S = UGrifinikProgressSubsystem::Get(WorldContextObject);
	return S && S->HasStoryFlag(Flag);
}

void UGrifinikProgressLibrary::OpenWorldMap(const UObject* WorldContextObject)
{
	if (UGrifinikProgressSubsystem* S = UGrifinikProgressSubsystem::Get(WorldContextObject))
	{
		S->SetReturnToMap(true);
	}
	UGameplayStatics::OpenLevel(WorldContextObject, FName(GrifinikWorld::MenuMapPath()));
}

bool UGrifinikProgressLibrary::GetPendingReveal(const UObject* WorldContextObject, FName& From, FName& To)
{
	From = NAME_None;
	To = NAME_None;
	const UGrifinikProgressSubsystem* S = UGrifinikProgressSubsystem::Get(WorldContextObject);
	const UGrifinikProgressSave* P = S ? S->GetProgress() : nullptr;
	if (!P || !P->bPendingReveal)
	{
		return false;
	}
	From = P->RevealFrom;
	To = P->RevealTo;
	return true;
}

void UGrifinikProgressLibrary::GetStoryState(const UObject* WorldContextObject, TArray<FName>& CompletedMissions, TArray<FName>& StoryFlags)
{
	CompletedMissions.Reset();
	StoryFlags.Reset();
	const UGrifinikProgressSubsystem* S = UGrifinikProgressSubsystem::Get(WorldContextObject);
	if (const UGrifinikProgressSave* P = S ? S->GetProgress() : nullptr)
	{
		CompletedMissions = P->CompletedMissions;
		StoryFlags = P->StoryFlags;
	}
}
