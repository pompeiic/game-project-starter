#include "PlaytestPerf.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "DynamicRHI.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "GenericPlatform/GenericWindow.h"
#include "HAL/PlatformMemory.h"
#include "HAL/PlatformMisc.h"
#include "HAL/PlatformTime.h"
#include "Misc/App.h"
#include "RHIGlobals.h"
#include "RenderTimer.h"
#include "Slate/SceneViewport.h"
#include "UnrealClient.h"
#include "UnrealEngine.h"

void FPlaytestFrameAccumulator::Reset()
{
	FMemory::Memzero(Histogram, sizeof(Histogram));
	Count = 0;
	SumMs = 0.0;
	WorstMs = 0.f;
	Hitches50 = 0;
}

float FPlaytestFrameAccumulator::Percentile(float P) const
{
	if (Count <= 0)
	{
		return 0.f;
	}
	// Nearest rank: the smallest frame time with at least P % of the frames at or below it.
	const int64 Rank = FMath::Clamp<int64>((int64)FMath::CeilToDouble(FMath::Clamp(P, 0.f, 100.f) / 100.0 * (double)Count), 1, Count);
	int64 Seen = 0;
	for (int32 I = 0; I < NumBuckets; ++I)
	{
		Seen += Histogram[I];
		if (Seen >= Rank)
		{
			return FMath::Min((I + 0.5f) * BucketMs, WorstMs);
		}
	}
	return WorstMs;
}

void FPlaytestPerfSampler::Sample()
{
	const float FrameMs = (float)(FApp::GetDeltaTime() * 1000.0);
	const float GameMs = FPlatformTime::ToMilliseconds(GGameThreadTime);
	const float RenderMs = FPlatformTime::ToMilliseconds(GRenderThreadTime);
	const uint32 GpuCycles = RHIGetGPUFrameCycles();
	const float GpuMs = GpuCycles > 0 ? FPlatformTime::ToMilliseconds(GpuCycles) : -1.f;
	RecordFrame(FrameMs, FPlatformTime::Seconds(), GameMs, RenderMs, GpuMs);
}

void FPlaytestPerfSampler::RecordFrame(float FrameMs, double Now, float GameMs, float RenderMs, float GpuMs)
{
	if (SampleStart < 0.0)
	{
		SampleStart = Now;
	}
	Current.Record(FrameMs);
	const double Elapsed = Now - SampleStart;
	if (Elapsed < 1.0)
	{
		return;
	}
	FPlaytestPerfSample Sample;
	Sample.FrameMs = Current.AverageMs();
	Sample.Fps = Elapsed > 0.0 ? (float)(Current.Count / Elapsed) : 0.f;
	Sample.GameMs = GameMs;
	Sample.RenderMs = RenderMs;
	Sample.GpuMs = GpuMs;
	Sample.Hitches50 = Current.Hitches50;
	Sample.WorstMs = Current.WorstMs;
	if (Samples.Num() >= MaxSamples)
	{
		Samples.RemoveAt(0, 1, EAllowShrinking::No);
	}
	Samples.Add(Sample);
	Current.Reset();
	SampleStart = Now;
}

namespace
{
	double PlaytestRound(double V, double Step)
	{
		return FMath::RoundToDouble(V / Step) * Step;
	}

	/** Median of the known (>= 0) values of one field; -1 when none. */
	float PlaytestMedian(const TArray<FPlaytestPerfSample>& Samples, float FPlaytestPerfSample::* Field)
	{
		TArray<float> Values;
		for (const FPlaytestPerfSample& S : Samples)
		{
			if (S.*Field >= 0.f)
			{
				Values.Add(S.*Field);
			}
		}
		if (Values.IsEmpty())
		{
			return -1.f;
		}
		Values.Sort();
		return Values[Values.Num() / 2];
	}

	void SetKnown(FJsonObject& Obj, const TCHAR* Key, float Value)
	{
		if (Value >= 0.f)
		{
			Obj.SetNumberField(Key, PlaytestRound(Value, 0.01));
		}
		else
		{
			Obj.SetField(Key, MakeShared<FJsonValueNull>());
		}
	}
}

TSharedPtr<FJsonObject> FPlaytestPerfSampler::ToJson() const
{
	if (Samples.IsEmpty())
	{
		return nullptr;
	}
	const TSharedRef<FJsonObject> Perf = MakeShared<FJsonObject>();
	TArray<TSharedPtr<FJsonValue>> Fps;
	TArray<TSharedPtr<FJsonValue>> FrameMs;
	int32 Hitches = 0;
	float Worst = 0.f;
	for (const FPlaytestPerfSample& S : Samples)
	{
		Fps.Add(MakeShared<FJsonValueNumber>(PlaytestRound(S.Fps, 0.1)));
		FrameMs.Add(MakeShared<FJsonValueNumber>(PlaytestRound(S.FrameMs, 0.01)));
		Hitches += S.Hitches50;
		Worst = FMath::Max(Worst, S.WorstMs);
	}
	Perf->SetArrayField(TEXT("fps"), Fps);
	Perf->SetArrayField(TEXT("frame_ms"), FrameMs);
	SetKnown(*Perf, TEXT("game_ms"), PlaytestMedian(Samples, &FPlaytestPerfSample::GameMs));
	SetKnown(*Perf, TEXT("render_ms"), PlaytestMedian(Samples, &FPlaytestPerfSample::RenderMs));
	SetKnown(*Perf, TEXT("gpu_ms"), PlaytestMedian(Samples, &FPlaytestPerfSample::GpuMs));
	Perf->SetNumberField(TEXT("hitches_50"), Hitches);
	Perf->SetNumberField(TEXT("worst_frame_ms"), PlaytestRound(Worst, 0.01));
	return Perf;
}

TSharedRef<FJsonObject> FPlaytestPerfSampler::MakePlatformJson()
{
	const TSharedRef<FJsonObject> Platform = MakeShared<FJsonObject>();
	Platform->SetStringField(TEXT("os"), FString(FPlatformProperties::IniPlatformName()) + TEXT(" ") + FPlatformMisc::GetOSVersion());
	Platform->SetStringField(TEXT("cpu"), FPlatformMisc::GetCPUBrand().TrimStartAndEnd());
	Platform->SetStringField(TEXT("gpu"), FString(GRHIAdapterName).TrimStartAndEnd());
	Platform->SetStringField(TEXT("rhi"), GDynamicRHI ? FString(GDynamicRHI->GetName()) : FString(TEXT("none")));
	Platform->SetNumberField(TEXT("ram_gb"), (double)FPlatformMemory::GetConstants().TotalPhysicalGB);

	FIntPoint Size(GSystemResolution.ResX, GSystemResolution.ResY);
	const FSceneViewport* SceneViewport = GEngine && GEngine->GameViewport ? GEngine->GameViewport->GetGameViewport() : nullptr;
	if (SceneViewport)
	{
		const FIntPoint ViewportSize = SceneViewport->GetSizeXY();
		if (ViewportSize.X > 0 && ViewportSize.Y > 0)
		{
			Size = ViewportSize;
		}
	}
	Platform->SetStringField(TEXT("resolution"), FString::Printf(TEXT("%dx%d"), Size.X, Size.Y));
	const TCHAR* Mode = TEXT("windowed");
	switch (GSystemResolution.WindowMode)
	{
	case EWindowMode::Fullscreen: Mode = TEXT("fullscreen"); break;
	case EWindowMode::WindowedFullscreen: Mode = TEXT("windowed_fullscreen"); break;
	default: break;
	}
	Platform->SetStringField(TEXT("window_mode"), Mode);
	return Platform;
}
