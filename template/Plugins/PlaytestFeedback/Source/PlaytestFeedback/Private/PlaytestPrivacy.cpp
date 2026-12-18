#include "PlaytestPrivacy.h"
#include "HAL/PlatformProcess.h"
#include "Internationalization/Regex.h"

namespace
{
	/** Replaces every match of Pattern; Make builds the replacement from the matcher. */
	template <typename FMake>
	FString PlaytestReplaceAll(const FString& Text, const FRegexPattern& Pattern, FMake&& Make)
	{
		FRegexMatcher Matcher(Pattern, Text);
		FString Out;
		int32 Last = 0;
		bool bAny = false;
		while (Matcher.FindNext())
		{
			const int32 Begin = Matcher.GetMatchBeginning();
			const int32 End = Matcher.GetMatchEnding();
			Out += Text.Mid(Last, Begin - Last);
			Out += Make(Matcher);
			Last = End;
			bAny = true;
		}
		if (!bAny)
		{
			return Text;
		}
		Out += Text.Mid(Last);
		return Out;
	}

	const TCHAR* const GPersonalOptionKeys[] = {
		TEXT("Name"), TEXT("PlayerName"), TEXT("Password"), TEXT("PlayerId"), TEXT("UserId"), TEXT("Slots"),
		TEXT("Lobby"), TEXT("LobbyId"), TEXT("Token"), TEXT("Ticket"), TEXT("Auth"), TEXT("Email"),
	};

	bool IsPersonalOptionKey(const FString& Key)
	{
		for (const TCHAR* P : GPersonalOptionKeys)
		{
			if (Key.Equals(P, ESearchCase::IgnoreCase))
			{
				return true;
			}
		}
		return false;
	}
}

FString PlaytestPrivacy::ScrubTextWith(const FString& Text, const FString& UserName, const FString& MachineName)
{
	if (Text.IsEmpty())
	{
		return Text;
	}

	// Profile folders first: they name the account even when it isn't this machine's user (copied paths, other drives).
	const FRegexPattern WindowsUsers(TEXT("([A-Za-z]):([\\\\/])Users([\\\\/])[^\\\\/\\r\\n\"'<>|]+([\\\\/])"), ERegexPatternFlags::CaseInsensitive);
	FString Out = PlaytestReplaceAll(Text, WindowsUsers, [](FRegexMatcher& M)
	{
		return M.GetCaptureGroup(1) + TEXT(":") + M.GetCaptureGroup(2) + TEXT("Users") + M.GetCaptureGroup(3) + TEXT("<user>") + M.GetCaptureGroup(4);
	});
	const FRegexPattern PosixHome(TEXT("(^|[\\s\"'=(:])(/home/|/Users/)[^/\\r\\n\"'<>|]+/"));
	Out = PlaytestReplaceAll(Out, PosixHome, [](FRegexMatcher& M)
	{
		return M.GetCaptureGroup(1) + M.GetCaptureGroup(2) + TEXT("<user>/");
	});

	const FRegexPattern Email(TEXT("[A-Za-z0-9._%+\\-]+@[A-Za-z0-9.\\-]+\\.[A-Za-z]{2,}"));
	Out = PlaytestReplaceAll(Out, Email, [](FRegexMatcher&) { return FString(TEXT("<email>")); });

	// IPv4 addresses: four numbers 0..255, not part of a longer dotted number (version strings stay).
	const FRegexPattern Ipv4(TEXT("(?<!\\d)(?<!\\d\\.)(\\d{1,3})\\.(\\d{1,3})\\.(\\d{1,3})\\.(\\d{1,3})(?!\\d)(?!\\.\\d)"));
	Out = PlaytestReplaceAll(Out, Ipv4, [](FRegexMatcher& M)
	{
		for (int32 Group = 1; Group <= 4; ++Group)
		{
			if (FCString::Atoi(*M.GetCaptureGroup(Group)) > 255)
			{
				return M.GetCaptureGroup(1) + TEXT(".") + M.GetCaptureGroup(2) + TEXT(".") + M.GetCaptureGroup(3) + TEXT(".") + M.GetCaptureGroup(4);
			}
		}
		return FString(TEXT("<ip>"));
	});

	// URL / travel options that identify people: ?Name=Alice -> ?Name=<removed> (anywhere in the text, e.g. a logged URL).
	const FRegexPattern Options(TEXT("([?&])([A-Za-z]+)=([^?&\\s\"']*)"));
	Out = PlaytestReplaceAll(Out, Options, [](FRegexMatcher& M)
	{
		const FString Key = M.GetCaptureGroup(2);
		if (IsPersonalOptionKey(Key))
		{
			return M.GetCaptureGroup(1) + Key + TEXT("=<removed>");
		}
		return M.GetCaptureGroup(1) + Key + TEXT("=") + M.GetCaptureGroup(3);
	});

	if (UserName.Len() >= 3)
	{
		Out = Out.Replace(*UserName, TEXT("<user>"), ESearchCase::IgnoreCase);
	}
	if (MachineName.Len() >= 3)
	{
		Out = Out.Replace(*MachineName, TEXT("<machine>"), ESearchCase::IgnoreCase);
	}
	return Out;
}

FString PlaytestPrivacy::ScrubText(const FString& Text)
{
	return ScrubTextWith(Text, FPlatformProcess::UserName(false), FPlatformProcess::ComputerName());
}

FString PlaytestPrivacy::StripPersonalOptions(const FString& Options)
{
	FString Head = Options;
	FString Tail;
	if (!Options.Split(TEXT("?"), &Head, &Tail))
	{
		return Options;
	}
	TArray<FString> Parts;
	Tail.ParseIntoArray(Parts, TEXT("?"), true);
	FString Out = Head;
	for (const FString& Part : Parts)
	{
		FString Key = Part;
		Part.Split(TEXT("="), &Key, nullptr);
		Key.TrimStartAndEndInline();
		if (!IsPersonalOptionKey(Key))
		{
			Out += TEXT("?") + Part;
		}
	}
	return Out;
}
