#pragma once

#include "CoreMinimal.h"

class FJsonObject;

/**
 * Frame times of one second, O(1) per frame: a histogram (0.25 ms buckets up to 250 ms, then one overflow bucket), so
 * percentiles stay exact to a bucket without keeping the frames.
 */
struct FPlaytestFrameAccumulator
{
	static constexpr float BucketMs = 0.25f;
	static constexpr int32 NumBuckets = 1000; // 0 .. 250 ms; index NumBuckets = overflow

	FPlaytestFrameAccumulator() { Reset(); }

	void Record(float FrameMs)
	{
		const float Ms = FMath::Max(FrameMs, 0.f);
		const int32 Bucket = FMath::Min((int32)(Ms * (1.f / BucketMs)), NumBuckets);
		++Histogram[Bucket];
		++Count;
		SumMs += Ms;
		WorstMs = FMath::Max(WorstMs, Ms);
		Hitches50 += Ms > 50.f ? 1 : 0;
	}

	void Reset();

	/** Frame time at percentile P (0..100), the middle of the bucket that holds it; 0 without frames. */
	float Percentile(float P) const;
	float AverageMs() const { return Count > 0 ? (float)(SumMs / Count) : 0.f; }

	uint32 Histogram[NumBuckets + 1];
	int64 Count = 0;
	double SumMs = 0.0;
	float WorstMs = 0.f;
	int32 Hitches50 = 0;
};

/** One sample per real second. Values < 0 = unknown. */
struct FPlaytestPerfSample
{
	float Fps = 0.f;
	float FrameMs = 0.f;
	float GameMs = -1.f;
	float RenderMs = -1.f;
	float GpuMs = -1.f;
	int32 Hitches50 = 0;
	float WorstMs = 0.f;
};

/**
 * The last 60 one-second samples (report.json "perf"). The subsystem's per-frame FTSTicker calls Sample(), which records
 * FApp::GetDeltaTime and closes a sample every real second, so it keeps counting while the world is paused.
 */
class FPlaytestPerfSampler
{
public:
	static constexpr int32 MaxSamples = 60;

	/** One frame from the engine's globals (game thread). */
	void Sample();

	/** Pure: one frame of FrameMs at real time Now; closes a sample after one second (thread-stat values sampled then). */
	void RecordFrame(float FrameMs, double Now, float GameMs, float RenderMs, float GpuMs);

	/** {fps:[..], frame_ms:[..], game_ms, render_ms, gpu_ms, hitches_50, worst_frame_ms}; null without samples. */
	TSharedPtr<FJsonObject> ToJson() const;

	const TArray<FPlaytestPerfSample>& GetSamples() const { return Samples; }

	/** Hardware and display (report.json "platform"). Never the machine name, user name, MAC or IP. Game thread. */
	static TSharedRef<FJsonObject> MakePlatformJson();

private:
	FPlaytestFrameAccumulator Current;
	double SampleStart = -1.0;
	TArray<FPlaytestPerfSample> Samples;
};
