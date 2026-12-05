using UnrealBuildTool;

public class SecretOfGrifinikEditorTarget : TargetRules
{
	public SecretOfGrifinikEditorTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Editor;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("SecretOfGrifinik");
	}
}
