#include "PlaytestBuildStamp.h"
#include "Misc/App.h"
#include "Misc/ConfigCacheIni.h"

// Only this file includes the generated header, so a new commit recompiles one file.
#if defined(__has_include)
#if __has_include("PlaytestBuildStampGenerated.h")
#include "PlaytestBuildStampGenerated.h"
#endif
#endif

#ifndef PLAYTEST_BUILD_SHA
#define PLAYTEST_BUILD_SHA "unknown"
#endif
#ifndef PLAYTEST_BUILD_BRANCH
#define PLAYTEST_BUILD_BRANCH "unknown"
#endif
#ifndef PLAYTEST_BUILD_DATE
#define PLAYTEST_BUILD_DATE "unknown"
#endif

const FPlaytestBuildStamp& FPlaytestBuildStamp::Get()
{
	static const FPlaytestBuildStamp Stamp = []
	{
		FPlaytestBuildStamp S;
		S.Sha = UTF8_TO_TCHAR(PLAYTEST_BUILD_SHA);
		S.Branch = UTF8_TO_TCHAR(PLAYTEST_BUILD_BRANCH);
		S.Date = UTF8_TO_TCHAR(PLAYTEST_BUILD_DATE);
		if (GConfig)
		{
			GConfig->GetString(TEXT("/Script/EngineSettings.GeneralProjectSettings"), TEXT("ProjectVersion"), S.Version, GGameIni);
		}
		if (S.Version.IsEmpty())
		{
			S.Version = TEXT("unknown");
		}
		S.Config = LexToString(FApp::GetBuildConfiguration());
		return S;
	}();
	return Stamp;
}

FString FPlaytestBuildStamp::ToShortString() const
{
	return FString::Printf(TEXT("%s | %s | %s | %s"), *Version, *Sha, *Date.Left(10), *Config);
}
