using UnrealBuildTool;

public class SecretOfGrifinikTarget : TargetRules
{
	public SecretOfGrifinikTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Game;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("SecretOfGrifinik");
	}
}
