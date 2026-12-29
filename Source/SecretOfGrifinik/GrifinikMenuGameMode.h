// The main menu level (L_MainMenu): its game mode and the player controller that runs the menu.
//
// The controller owns the camera above the world map and the menu widget. Continue / New Game fly the camera from
// the overview down to the place where you are in the story (one smooth move), show the location card, then fade
// to black and open the mission at the right checkpoint. Coming back from a mission ("Back to the map" in the pause
// menu) starts at that place and pulls back to the overview. After a finished mission the map first shows the
// helicopter's flight from that place to where the story goes next: the dotted line runs into the fog, the fog
// clears there and the new place's card comes up, then the menu comes back.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/PlayerController.h"
#include "GrifinikMenuGameMode.generated.h"

class ACameraActor;
class AGrifinikWorldMap;
class UGrifinikMenuWidget;

UCLASS()
class SECRETOFGRIFINIK_API AGrifinikMenuGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	AGrifinikMenuGameMode();
};

UENUM()
enum class EGrifinikMenuFlow : uint8
{
	Intro,          // fading in from black, the menu slides in
	Overview,       // the map from above, the menu is waiting
	FlyIn,          // the camera dives to a place
	Hold,           // the location card is up
	FadeOut,        // fading to black before the mission opens
	FlyBack,        // the camera pulls back to the overview
	ReturnIntro,    // back from a mission: starting at the place, then pulling back
	Reveal,         // a mission was just finished: the flight from its place to the new one, the fog clears there
	Stay,           // ...then the map waits above the new place for as long as you like: Continue or Main menu
};

UENUM()
enum class EGrifinikMenuPurpose : uint8
{
	None,
	Continue,
	NewGame,
	Epilogue,       // the mission is complete: the card, the helicopter's route, back to the menu
};

USTRUCT()
struct FGrifinikCamPose
{
	GENERATED_BODY()

	FVector Focus = FVector::ZeroVector;
	float Distance = 20000.0f;
	float Pitch = -50.0f;
	float Yaw = 0.0f;
	float Fov = 50.0f;
};

UCLASS()
class SECRETOFGRIFINIK_API AGrifinikMenuPlayerController : public APlayerController
{
	GENERATED_BODY()

public:
	AGrifinikMenuPlayerController();

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

	// for the play test
	EGrifinikMenuFlow GetFlow() const { return Flow; }
	EGrifinikMenuPurpose GetPurpose() const { return Purpose; }
	UGrifinikMenuWidget* GetMenu() const { return Menu; }
	AGrifinikWorldMap* GetMap() const { return Map; }
	ACameraActor* GetMapCamera() const { return MapCamera; }
	FName GetFlightTarget() const { return TargetLocation; }
	/** Where a mission would start if it were opened now (debug: what Continue requested). */
	int32 GetLastRequestedStart() const { return LastRequestedStart; }
	/** The flight the map is showing after a finished mission (none when it is not showing one). */
	FName GetRevealFrom() const { return Flow == EGrifinikMenuFlow::Reveal ? RevealFrom : NAME_None; }
	FName GetRevealTo() const { return Flow == EGrifinikMenuFlow::Reveal ? RevealTo : NAME_None; }

	/** Seconds of the whole flight to a new place after a mission (the card at the new place comes near the end). */
	UPROPERTY(EditAnywhere, Category = "Menu")
	float RevealSeconds = 12.5f;

	/** Seconds of the camera's dive to a place (and of the pull back). */
	UPROPERTY(EditAnywhere, Category = "Menu")
	float FlightSeconds = 2.8f;

	/** How long the location card stays before the mission opens. */
	UPROPERTY(EditAnywhere, Category = "Menu")
	float HoldSeconds = 2.5f;

private:
	void OnMenuAction(FName Action);
	void RefreshFromProgress(bool bMapToo = true);
	void StartFlight(EGrifinikMenuPurpose InPurpose, FName Location);
	void StartFlyBack();
	void EndHold(bool bBack);
	void EnterOverview();
	void OpenMission();
	void StartReveal(FName InFrom, FName InTo);
	void FinishReveal();
	void EnterStay();
	void LeaveStay(bool bToMission);
	/** The camera high enough above two places to see the flight between them. */
	FGrifinikCamPose TravelPose(FName A, FName B) const;
	void UpdateCamera(float DeltaSeconds);
	void UpdateLabels();
	void ApplyPose(const FGrifinikCamPose& Pose);
	FGrifinikCamPose OverviewPose() const;
	FGrifinikCamPose LocationPose(FName Location) const;
	/** Close above a place, drifting very slowly without an end (T seconds since the camera got there). */
	FGrifinikCamPose StayPose(FName Location, float T) const;
	FGrifinikCamPose CurrentPose() const { return Current; }
	static FGrifinikCamPose Blend(const FGrifinikCamPose& A, const FGrifinikCamPose& B, float T, float Arc);

	UPROPERTY()
	TObjectPtr<AGrifinikWorldMap> Map;

	UPROPERTY()
	TObjectPtr<ACameraActor> MapCamera;

	UPROPERTY()
	TObjectPtr<UGrifinikMenuWidget> Menu;

	EGrifinikMenuFlow Flow = EGrifinikMenuFlow::Intro;
	EGrifinikMenuPurpose Purpose = EGrifinikMenuPurpose::None;
	float FlowTime = 0.0f;
	float DriftClock = 0.0f;
	float HoldLength = 2.5f;
	float LabelAlpha = 0.0f;
	FName TargetLocation;
	FGrifinikCamPose From;
	FGrifinikCamPose Current;
	bool bCardShown = false;
	bool bRevealStarted = false;
	bool bMenuReturned = false;
	bool bRouteStarted = false;
	bool bFromCardHidden = false;
	FName RevealFrom;
	FName RevealTo;
	TArray<FName> VisitedBefore;
	FName LastBefore;
	int32 PendingStart = 0;
	int32 LastRequestedStart = -1;
	FString PendingMap;
};
