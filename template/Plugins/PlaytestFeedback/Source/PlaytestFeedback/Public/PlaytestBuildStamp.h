#pragma once

#include "CoreMinimal.h"

/**
 * Which build this is (report.json "build"). The git part is compiled in: PlaytestFeedback.Build.cs writes
 * Intermediate/PlaytestFeedbackStamp/PlaytestBuildStampGenerated.h (short SHA, branch, commit date) whenever it changes;
 * a build without git says "unknown". Version = ProjectVersion (GeneralProjectSettings), Config = Development, Shipping, ...
 */
struct PLAYTESTFEEDBACK_API FPlaytestBuildStamp
{
	FString Sha;
	FString Branch;
	/** Commit date, ISO 8601 with offset (git %cI). */
	FString Date;
	FString Version;
	FString Config;

	static const FPlaytestBuildStamp& Get();

	/** "1.0.0 | a1b2c3d | 2026-01-31 | Development". */
	FString ToShortString() const;
};
