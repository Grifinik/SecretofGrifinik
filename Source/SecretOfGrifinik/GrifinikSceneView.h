// The player's view and body in two scenes. In the girl's room: you look back at the girl on your sleeve, the blast throws
// you on your butt, you sit there and see your own legs, and at the end you get up. Beside the dead guard: you kneel down
// and take the pistol out of his hand. The view moves by itself; what the player does with the mouse is added to it.
// Finish() always gives back the normal body, camera and controls.

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Components/PrimitiveComponent.h"
#include "GrifinikSceneView.generated.h"

class ACharacter;
class UAnimSequence;
class UCameraComponent;
class USkeletalMeshComponent;
class UStaticMeshComponent;

UENUM(BlueprintType)
enum class EGrifinikScene : uint8
{
	None,      // the normal game
	Stand,     // your body stands still, only the view turns
	Fall,
	Sit,
	GetUp,
	Approach,  // you step to your place beside the guard...
	Take       // ...kneel down and take the pistol out of his hand
};

UCLASS()
class SECRETOFGRIFINIK_API UGrifinikSceneView : public UActorComponent
{
	GENERATED_BODY()

public:
	UGrifinikSceneView();

	/** The scene view of the player (made the first time it is needed). */
	UFUNCTION(BlueprintCallable, Category = "Grifinik|Scene")
	static UGrifinikSceneView* Of(AActor* Player);

	/** From now on your body stays as it stands; the mouse only turns the view. */
	UFUNCTION(BlueprintCallable, Category = "Grifinik|Scene")
	void HoldStill();

	/** The view turns by itself to Yaw / Pitch (degrees, seen from the body; - = left / down), stays, and comes back.
	 *  Meanwhile you lean Lean cm that way and Rise cm up, to look over your own shoulder. */
	UFUNCTION(BlueprintCallable, Category = "Grifinik|Scene")
	void LookBack(float Yaw, float Pitch, float In, float Hold, float Out, float Lean, float Rise);

	UFUNCTION(BlueprintCallable, Category = "Grifinik|Scene")
	void Fall();

	UFUNCTION(BlueprintCallable, Category = "Grifinik|Scene")
	void GetUp();

	/** The dead guard sits against his wall and holds the pistol (made here the first time) in his left hand. */
	UFUNCTION(BlueprintCallable, Category = "Grifinik|Scene")
	static void PutPistolInHand(USkeletalMeshComponent* Guard);

	/** You step to your place beside this guard (ApproachTime), kneel down, open his fingers and take the pistol. When you
	 *  stand again the normal game goes on by itself. */
	UFUNCTION(BlueprintCallable, Category = "Grifinik|Scene")
	void TakePistol(USkeletalMeshComponent* Guard);

	UFUNCTION(BlueprintCallable, Category = "Grifinik|Scene")
	void Finish();

	UFUNCTION(BlueprintPure, Category = "Grifinik|Scene")
	EGrifinikScene GetStage() const { return Stage; }

	/** On the floor: thrown down, sitting, or still getting up. */
	UFUNCTION(BlueprintPure, Category = "Grifinik|Scene")
	bool IsDown() const { return Stage == EGrifinikScene::Fall || Stage == EGrifinikScene::Sit || Stage == EGrifinikScene::GetUp; }

	UFUNCTION(BlueprintPure, Category = "Grifinik|Scene")
	USkeletalMeshComponent* GetFallBody() const { return FallBody; }

	/** The pistol in the scene with the guard: in his hand first, then in yours. */
	UFUNCTION(BlueprintPure, Category = "Grifinik|Scene")
	UStaticMeshComponent* GetScenePistol() const { return Pistol; }

	/** Seconds since this part of the scene began. */
	UFUNCTION(BlueprintPure, Category = "Grifinik|Scene")
	float GetStageTime() const { return StageTime; }

	/** You never look so far down that you would see into your own collar (your body has no head): a soft stop. Call it
	 *  every frame; during a scene the scene does it itself. */
	UFUNCTION(BlueprintCallable, Category = "Grifinik|Scene")
	static void KeepLookUp(AActor* Player, float DeltaSeconds);

	/** From the head bone of the falling body to the eyes (cm): up, and level in the direction you look. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Grifinik|Scene")
	float EyesUp = 7.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Grifinik|Scene")
	float EyesAhead = 13.0f;

	/** Looking back at the girl: how much darker the picture gets (stops of exposure). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Grifinik|Scene")
	float LookDarker = 1.6f;

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* Tick) override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	void SetStage(EGrifinikScene NewStage, const TCHAR* AnimName, bool bLoop, float Fade);
	FVector2D Script() const;
	void ShowFallBody();

	/** The camera sits on the body of the scene, not on the normal one. */
	bool OnSceneBody() const { return IsDown() || Stage == EGrifinikScene::Take; }

	UPROPERTY(Transient)
	TObjectPtr<USkeletalMeshComponent> FallBody;

	UPROPERTY(Transient)
	TObjectPtr<USkeletalMeshComponent> OwnBody;      // the first-person body (CamRig)

	UPROPERTY(Transient)
	TObjectPtr<UCameraComponent> Camera;

	UPROPERTY(Transient)
	TObjectPtr<UClass> MeshAnimClass;

	UPROPERTY(Transient)
	TObjectPtr<USkeletalMeshComponent> Guard;        // whose pistol you take

	UPROPERTY(Transient)
	TObjectPtr<UStaticMeshComponent> Pistol;

	bool bPistolIsMine = false;
	FVector FromPlace = FVector::ZeroVector;         // your way to the place beside him
	FVector ToPlace = FVector::ZeroVector;
	float FromYaw = 0.0f;

	EGrifinikScene Stage = EGrifinikScene::None;
	float StageTime = 0.0f;
	float StageLength = 0.0f;
	float BodyYaw = 0.0f;
	bool bYawBefore = true;
	bool bOwnBodyShown = true;
	EFirstPersonPrimitiveType KindBefore = EFirstPersonPrimitiveType::None;
	FVector CameraPlace = FVector::ZeroVector;       // where the camera sits on the normal body (relative)
	float DownWeight = 0.0f;                         // 0 = the camera on the normal body, 1 = on the falling one

	FVector2D LastScript = FVector2D::ZeroVector;    // the view's own movement so far (yaw, pitch)
	FVector2D Rest = FVector2D::ZeroVector;          // what was left of the player's own look when the blast came
	FVector2D YawLimit = FVector2D(-110.0, 110.0);

	bool bLooking = false;
	float LookTime = 0.0f, LookIn = 1.0f, LookHold = 1.0f, LookOut = 1.0f, LookLean = 0.0f, LookRise = 0.0f;
	FVector2D LookTurn = FVector2D::ZeroVector;
	double LookFloor = -56.0;                        // how far down the look back goes (degrees)
	float LookWeight() const;
};
