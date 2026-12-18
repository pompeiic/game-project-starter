#pragma once

#include "CoreMinimal.h"
#include "HAL/CriticalSection.h"
#include "Misc/OutputDevice.h"
#include <atomic>

class FJsonValue;

/**
 * Keeps the last log lines worth reading next to a report (recent.log): every warning and error, plus lines of the
 * configured categories (optionally only those starting with a configured prefix). Fed from any thread through GLog.
 * Process-wide: Get() returns the one instance; the subsystem attaches it to GLog while at least one game instance uses it.
 */
class PLAYTESTFEEDBACK_API FPlaytestLogRing final : public FOutputDevice
{
public:
	static constexpr int32 MaxLineChars = 600;

	static FPlaytestLogRing& Get();

	FPlaytestLogRing() = default;

	/** Replaces the filter and capacity (drops the lines kept so far when the capacity changes). */
	void Configure(const TArray<FName>& InCategories, const TArray<FString>& InPrefixes, int32 InCapacity);
	void SetEnabled(bool bInEnabled) { bEnabled = bInEnabled; }

	/** Attach to / detach from GLog with a use count (several game instances in one process share the ring). */
	void AddUser();
	void RemoveUser();

	/** The filter alone (pure). */
	bool Accepts(ELogVerbosity::Type Verbosity, const FName& Category, const TCHAR* Text) const;

	/** Adds a line at the given real time and frame when the filter accepts it. */
	void AddLine(double RealSeconds, uint64 Frame, const FName& Category, ELogVerbosity::Type Verbosity, const TCHAR* Text);

	/** Lines not older than Seconds before Now, oldest first: "%+.3f f<frame> <Category>: <text>\n" (offset to Now). */
	FString Recent(double Now, double Seconds) const;
	/** Recent(FPlatformTime::Seconds(), Seconds). */
	FString Recent(double Seconds) const;

	int32 Num() const;
	void Reset();

	// FOutputDevice
	using FOutputDevice::Serialize;
	virtual void Serialize(const TCHAR* Text, ELogVerbosity::Type Verbosity, const FName& Category) override;
	virtual bool CanBeUsedOnAnyThread() const override { return true; }
	virtual bool CanBeUsedOnMultipleThreads() const override { return true; }

private:
	struct FLine
	{
		double Real = 0.0;
		uint64 Frame = 0;
		FName Category;
		FString Text;
	};

	mutable FCriticalSection Lock;
	TArray<FLine> Lines;
	int32 Next = 0;
	int32 Capacity = 4000;
	TArray<FName> Categories;
	TArray<FString> Prefixes;
	std::atomic<bool> bEnabled { true };
	int32 Users = 0;
	bool bAttached = false;
};

/** Recent key and button presses (no axes, no typed text), newest last. Game thread. */
class PLAYTESTFEEDBACK_API FPlaytestInputRing
{
public:
	struct FPress
	{
		FName Key;
		double Seconds = 0.0;
	};

	void Configure(int32 InCapacity);

	/**
	 * Records a press unless bTextFieldFocused (typed text never enters a report) or the ring is disabled. Returns whether it
	 * was recorded.
	 */
	bool RecordPress(const FName& Key, double Seconds, bool bTextFieldFocused);

	/** Oldest first. */
	TArray<FPress> Snapshot() const;
	/** [{key, ago_s}], newest last, ago_s relative to Now (one decimal place more than a frame: milliseconds). */
	TArray<TSharedPtr<FJsonValue>> ToJson(double Now) const;

	int32 Num() const { return Presses.Num(); }
	void Reset();

private:
	TArray<FPress> Presses;
	int32 Next = 0;
	int32 Capacity = 32;
};
