// Walking in a line: a soldier in front, you, and (sometimes) a soldier behind you, all on the same track. You look around
// freely, but you walk with the line: inside a narrow strip along the track, not past the soldier in front, not far back
// and not faster than a walk. The part of your steps that leads out of the strip is taken away softly: there is no wall,
// nothing pushes you, and the camera is left alone. Used by BP_OffshoreDirector (LineGo, LineTick, LineEnd).

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "GrifinikEscort.generated.h"

class ACharacter;

/** The player makes this part the first time a line starts. It works between your keys and your movement. */
UCLASS(Transient, NotBlueprintable)
class SECRETOFGRIFINIK_API UGrifinikEscort : public UActorComponent
{
	GENERATED_BODY()

public:
	UGrifinikEscort();

	/** The line starts. Front walks along Route (he has been sent already); bBack: Back walks behind you (BackRoute).
	 *  Beyond: a place after the route's end that you go to alone, still in the strip (zero = none). */
	UFUNCTION(BlueprintCallable, Category = "Grifinik|People")
	static void StartLine(ACharacter* You, AActor* Front, AActor* Back, bool bBack, const TArray<FVector>& Route, FVector Beyond);

	/** The soldier in front goes his own way now: he is not in your way any more. */
	UFUNCTION(BlueprintCallable, Category = "Grifinik|People")
	static void FrontLeaves(ACharacter* You);

	UFUNCTION(BlueprintCallable, Category = "Grifinik|People")
	static void EndLine(ACharacter* You);

	/** False too after a scene has taken the controls (that ends the line). */
	UFUNCTION(BlueprintPure, Category = "Grifinik|People")
	static bool InLine(const ACharacter* You);

	/** The way of the soldier behind you: to the place where you stood, then along the track. */
	UFUNCTION(BlueprintPure, Category = "Grifinik|People")
	static TArray<FVector> BackRoute(const ACharacter* You);

	/** How fast the soldier in front should walk now to keep your pace (cm/s). 0: he waits for you. -1: he is not in a line. */
	UFUNCTION(BlueprintPure, Category = "Grifinik|People")
	static double FrontPace(const ACharacter* You);

	/** The same for the soldier behind you. */
	UFUNCTION(BlueprintPure, Category = "Grifinik|People")
	static double BackPace(const ACharacter* You);

	/** How long you have not walked on (s). */
	UFUNCTION(BlueprintPure, Category = "Grifinik|People")
	static double StoodStill(const ACharacter* You);

	/** For the tests. Beside: how far you are from the track; Width: how far you may be; Ahead, Behind: how far in front of
	 *  you and behind you the two soldiers are, along the track (cm). */
	UFUNCTION(BlueprintPure, Category = "Grifinik|People")
	static void GetLine(const ACharacter* You, double& Beside, double& Width, double& Ahead, double& Behind);

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

private:
	/** A way from point to point, seen from above. */
	struct FTrack
	{
		TArray<FVector2D> Points;
		TArray<double> Way;                        // how far each point is from the first one

		void Set(const TArray<FVector2D>& InPoints);
		double Length() const { return Way.Num() > 0 ? Way.Last() : 0.0; }
		/** The place of the track next to At, not outside From..To. Returns how far along it is. */
		double Nearest(const FVector2D& At, double From, double To, FVector2D& Place, FVector2D& Ahead) const;
	};

	void Stop();
	void Measure(const ACharacter& You, float Dt);
	/** What is left of a speed (cm/s) inside the strip. */
	FVector2D Limit(const FVector2D& Speed) const;

	bool bOn = false;
	bool bHasBack = false;
	bool bKnown = false;
	bool bJoined = false;                          // you have been in the strip
	bool bFrontWaits = false;
	bool bBackWaits = true;
	FTrack Track, BackTrack;
	TArray<FVector> BackWay;
	TWeakObjectPtr<AActor> Front, Back;
	FVector2D Last = FVector2D::ZeroVector;
	FVector2D Out = FVector2D::ZeroVector;         // away from the track, and along it
	FVector2D Along = FVector2D(1.0, 0.0);
	double S = 0.0, Furthest = 0.0;                // how far along the track you are, and have been
	double FrontS = 0.0, BackS = 0.0;
	double Beside = 0.0, Width = 0.0;
	double ExtraSide = 0.0, ExtraBack = 0.0, ExtraAt = 0.0;   // more room, because something was in your way there
	double Ahead = 0.0, Behind = 0.0;
	double YourPace = 0.0;
	double PaceA = 0.0, PaceB = 0.0;
	double Still = 0.0, Stuck = 0.0, Held = 0.0, HeldFrontS = 0.0, FrontOff = 0.0;
};
