using UnrealBuildTool;

public class SecretOfGrifinik : ModuleRules
{
	public SecretOfGrifinik(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;

		PublicDependencyModuleNames.AddRange(new string[]
		{
			"Core", "CoreUObject", "Engine", "InputCore", "EnhancedInput",
			// the main menu, the world map and the pause menu
			"UMG", "Slate", "SlateCore", "ProceduralMeshComponent"
		});

		// the play tests press keys through the player controller (Scripts/test_menu.py)
		PrivateDependencyModuleNames.Add("ApplicationCore");
		if (Target.bBuildEditor)
		{
			// the menu test starts Play-In-Editor in a 1920 x 1080 window
			PrivateDependencyModuleNames.Add("UnrealEd");
		}
	}
}
