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
	const FGrifinikMission* Def = GrifinikWorld::FindMission(Mission);
	if (!Def || !Progress)
	{
		UE_LOG(LogGrifinik, Warning, TEXT("MarkMissionComplete: unknown mission %s"), *Mission.ToString());
		return;
	}
	Progress->bHasGame = true;
	Progress->MissionId = Mission;
	Progress->CheckpointId = TEXT("complete");
	Progress->CheckpointTitle = Def->EndTitle;
	Progress->LocationId = Def->EndLocation;
	Progress->VisitedLocations.AddUnique(Def->EndLocation);
	Progress->bMissionComplete = true;
	SaveProgress();
	UE_LOG(LogGrifinik, Log, TEXT("Mission complete: %s"), *Mission.ToString());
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
