// The player's view and body in two scenes. In the girl's room: you look back at the girl on your sleeve, the blast throws
// you on your butt, you sit there and see your own legs, and at the end you get up. Beside the dead guard: you kneel down
// and take the pistol out of his hand. In Mission 2: you give it to the soldier on the deck, and you climb into the
// helicopter and sit down. The view moves by itself; what the player does with the mouse is added to it.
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
	Approach,  // you step to your place (beside the guard, in front of the soldier, at the helicopter's door)...
	Take,      // ...kneel down and take the pistol out of his hand
	HandOver,  // ...hold your pistol out to the soldier, who takes it
	Climb,     // ...climb into the helicopter and sit down by its door
	Seat       // you sit there until Finish()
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

	/** You step to this place (your feet) in Seconds and turn to Yaw (world), then you stand still there. Again and again. */
	UFUNCTION(BlueprintCallable, Category = "Grifinik|Scene")
	void StandAt(FVector Feet, float Yaw, float Seconds);

	/** While you stand, fall or sit: the view goes this much further to the right / up (degrees) in Seconds, and stays. */
	UFUNCTION(BlueprintCallable, Category = "Grifinik|Scene")
	void Steer(float Yaw, float Pitch, float Seconds);

	/** In a scene: you look closer at something far away. Share of the usual angle of view (1 = as usual), in Seconds. */
	UFUNCTION(BlueprintCallable, Category = "Grifinik|Scene")
	void LookCloser(float Share, float Seconds);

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

	/** You step to your place in front of this soldier (0.6 s), take the pistol out of your coat and hold it out, and he takes
	 *  it and puts it away (4.8 s). Then the normal game goes on by itself. */
	UFUNCTION(BlueprintCallable, Category = "Grifinik|Scene")
	void HandOver(USkeletalMeshComponent* Soldier);

	/** You step to the helicopter's door, climb in (5.8 s) and sit on the seat beside it; you stay there until Finish(). */
	UFUNCTION(BlueprintCallable, Category = "Grifinik|Scene")
	void ClimbIn(AActor* Helicopter);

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

	/** The pistol you hand to the soldier: seen only between your coat and his hip. */
	UFUNCTION(BlueprintPure, Category = "Grifinik|Scene")
	UStaticMeshComponent* GetHandedPistol() const { return Handed; }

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
	bool OnSceneBody() const { return IsDown() || Stage >= EGrifinikScene::Take; }

	/** You step to this place (your mesh's origin on the floor) and turn to Yaw; then the scene Then begins. */
	bool StepTo(const FVector& Feet, double Yaw, EGrifinikScene Then, float Seconds);
	void BeginScene();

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

	UPROPERTY(Transient)
	TObjectPtr<UStaticMeshComponent> Handed;         // the pistol you give to the soldier

	UPROPERTY(Transient)
	TObjectPtr<AActor> Vehicle;                      // the helicopter you climb into

	EGrifinikScene Next = EGrifinikScene::Take;      // what comes after the approach
	FVector HeldEyes = FVector::ZeroVector;          // where your eyes were when you put your hand on the door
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
	FVector2D SteerFrom = FVector2D::ZeroVector, SteerTo = FVector2D::ZeroVector;
	float SteerTime = 0.0f, SteerLength = 1.0f;
	FVector2D Steered() const;
	float UsualFov = 0.0f;                           // 0 = nobody looks closer
	float CloserFrom = 1.0f, CloserTo = 1.0f, CloserTime = 0.0f, CloserLength = 1.0f;
	float Closer() const;
	float LookWeight() const;
};
