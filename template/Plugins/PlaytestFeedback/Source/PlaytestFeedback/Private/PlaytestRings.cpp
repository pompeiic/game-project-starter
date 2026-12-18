#include "PlaytestRings.h"
#include "CoreGlobals.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "HAL/PlatformTime.h"
#include "Misc/OutputDeviceRedirector.h"
#include "Misc/ScopeLock.h"

// --- Log ring ---------------------------------------------------------------------------------------------------------

FPlaytestLogRing& FPlaytestLogRing::Get()
{
	static FPlaytestLogRing Ring;
	return Ring;
}

void FPlaytestLogRing::Configure(const TArray<FName>& InCategories, const TArray<FString>& InPrefixes, int32 InCapacity)
{
	FScopeLock Guard(&Lock);
	Categories = InCategories;
	Prefixes.Reset();
	for (const FString& Prefix : InPrefixes)
	{
		if (!Prefix.IsEmpty())
		{
			Prefixes.Add(Prefix);
		}
	}
	const int32 NewCapacity = FMath::Max(16, InCapacity);
	if (NewCapacity != Capacity)
	{
		Capacity = NewCapacity;
		Lines.Reset();
		Next = 0;
	}
}

void FPlaytestLogRing::AddUser()
{
	check(IsInGameThread());
	if (Users++ == 0 && GLog && !bAttached)
	{
		GLog->AddOutputDevice(this);
		bAttached = true;
	}
}

void FPlaytestLogRing::RemoveUser()
{
	check(IsInGameThread());
	Users = FMath::Max(0, Users - 1);
	if (Users == 0 && bAttached)
	{
		if (GLog)
		{
			GLog->RemoveOutputDevice(this);
		}
		bAttached = false;
	}
}

bool FPlaytestLogRing::Accepts(ELogVerbosity::Type Verbosity, const FName& Category, const TCHAR* Text) const
{
	if (!Text)
	{
		return false;
	}
	const ELogVerbosity::Type Level = (ELogVerbosity::Type)(Verbosity & ELogVerbosity::VerbosityMask);
	if (Level != ELogVerbosity::NoLogging && Level <= ELogVerbosity::Warning)
	{
		return true; // Fatal, Error, Warning of every category
	}
	if (!Categories.Contains(Category))
	{
		return false;
	}
	if (Prefixes.Num() == 0)
	{
		return true;
	}
	for (const FString& Prefix : Prefixes)
	{
		if (FCString::Strnicmp(Text, *Prefix, Prefix.Len()) == 0)
		{
			return true;
		}
	}
	return false;
}

void FPlaytestLogRing::AddLine(double RealSeconds, uint64 Frame, const FName& Category, ELogVerbosity::Type Verbosity, const TCHAR* Text)
{
	FScopeLock Guard(&Lock);
	if (!Accepts(Verbosity, Category, Text))
	{
		return;
	}
	FLine Line;
	Line.Real = RealSeconds;
	Line.Frame = Frame;
	Line.Category = Category;
	Line.Text = FString(Text).Left(MaxLineChars);
	Line.Text.ReplaceCharInline(TEXT('\r'), TEXT(' '));
	Line.Text.ReplaceCharInline(TEXT('\n'), TEXT(' '));
	if (Lines.Num() < Capacity)
	{
		Lines.Add(MoveTemp(Line));
	}
	else
	{
		Lines[Next] = MoveTemp(Line);
		Next = (Next + 1) % Capacity;
	}
}

void FPlaytestLogRing::Serialize(const TCHAR* Text, ELogVerbosity::Type Verbosity, const FName& Category)
{
	if (!bEnabled.load(std::memory_order_relaxed) || !Text)
	{
		return;
	}
	AddLine(FPlatformTime::Seconds(), GFrameCounter, Category, Verbosity, Text);
}

FString FPlaytestLogRing::Recent(double Now, double Seconds) const
{
	FScopeLock Guard(&Lock);
	FString Out;
	const int32 Count = Lines.Num();
	for (int32 I = 0; I < Count; ++I)
	{
		const FLine& L = Lines[Count < Capacity ? I : (Next + I) % Capacity];
		if (L.Real < Now - Seconds || L.Real > Now)
		{
			continue;
		}
		Out += FString::Printf(TEXT("%+.3f f%llu %s: %s\n"), L.Real - Now, (unsigned long long)L.Frame, *L.Category.ToString(), *L.Text);
	}
	return Out;
}

FString FPlaytestLogRing::Recent(double Seconds) const
{
	return Recent(FPlatformTime::Seconds(), Seconds);
}

int32 FPlaytestLogRing::Num() const
{
	FScopeLock Guard(&Lock);
	return Lines.Num();
}

void FPlaytestLogRing::Reset()
{
	FScopeLock Guard(&Lock);
	Lines.Reset();
	Next = 0;
}

// --- Input ring -------------------------------------------------------------------------------------------------------

void FPlaytestInputRing::Configure(int32 InCapacity)
{
	const int32 NewCapacity = FMath::Max(0, InCapacity);
	if (NewCapacity != Capacity)
	{
		Capacity = NewCapacity;
		Reset();
	}
}

bool FPlaytestInputRing::RecordPress(const FName& Key, double Seconds, bool bTextFieldFocused)
{
	if (bTextFieldFocused || Capacity <= 0 || Key.IsNone())
	{
		return false;
	}
	FPress Press{ Key, Seconds };
	if (Presses.Num() < Capacity)
	{
		Presses.Add(Press);
	}
	else
	{
		Presses[Next] = Press;
		Next = (Next + 1) % Capacity;
	}
	return true;
}

TArray<FPlaytestInputRing::FPress> FPlaytestInputRing::Snapshot() const
{
	TArray<FPress> Out;
	const int32 Count = Presses.Num();
	Out.Reserve(Count);
	for (int32 I = 0; I < Count; ++I)
	{
		Out.Add(Presses[Count < Capacity ? I : (Next + I) % Capacity]);
	}
	return Out;
}

TArray<TSharedPtr<FJsonValue>> FPlaytestInputRing::ToJson(double Now) const
{
	TArray<TSharedPtr<FJsonValue>> Out;
	for (const FPress& Press : Snapshot())
	{
		const TSharedRef<FJsonObject> Obj = MakeShared<FJsonObject>();
		Obj->SetStringField(TEXT("key"), Press.Key.ToString());
		Obj->SetNumberField(TEXT("ago_s"), FMath::RoundToDouble(FMath::Max(0.0, Now - Press.Seconds) * 1000.0) / 1000.0);
		Out.Add(MakeShared<FJsonValueObject>(Obj));
	}
	return Out;
}

void FPlaytestInputRing::Reset()
{
	Presses.Reset();
	Next = 0;
}
