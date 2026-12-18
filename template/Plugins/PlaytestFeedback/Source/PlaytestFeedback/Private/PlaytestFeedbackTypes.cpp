#include "PlaytestFeedbackTypes.h"
#include "PlaytestPrivacy.h"

const TCHAR* PlaytestFeedback::SourceToString(EPlaytestFeedbackSource Source)
{
	switch (Source)
	{
	case EPlaytestFeedbackSource::Hotkey: return TEXT("hotkey");
	case EPlaytestFeedbackSource::PauseMenu: return TEXT("pause_menu");
	case EPlaytestFeedbackSource::Bookmark: return TEXT("bookmark");
	case EPlaytestFeedbackSource::Console: return TEXT("console");
	case EPlaytestFeedbackSource::Automation: return TEXT("automation");
	default: return TEXT("hotkey");
	}
}

FPlaytestContext::FPlaytestContext()
	: State(MakeShared<FJsonObject>())
{
}

bool FPlaytestContext::IsReservedName(const FString& Name)
{
	static const TCHAR* const Reserved[] = {
		TEXT("report.json"), TEXT("screenshot.png"), TEXT("screenshot_clean.png"), TEXT("log.txt"), TEXT("recent.log"),
	};
	for (const TCHAR* R : Reserved)
	{
		if (Name.Equals(R, ESearchCase::IgnoreCase))
		{
			return true;
		}
	}
	return false;
}

bool FPlaytestContext::IsValidAttachmentName(const FString& Name)
{
	if (Name.IsEmpty() || Name.Len() > 64 || Name[0] == TEXT('.') || IsReservedName(Name))
	{
		return false;
	}
	for (const TCHAR C : Name)
	{
		const bool bOk = (C >= TEXT('a') && C <= TEXT('z')) || (C >= TEXT('0') && C <= TEXT('9'))
			|| C == TEXT('_') || C == TEXT('.') || C == TEXT('-');
		if (!bOk)
		{
			return false;
		}
	}
	return true;
}

void FPlaytestContext::SetSection(const FString& Namespace, TSharedRef<FJsonObject> Section)
{
	const FString Key = Namespace.TrimStartAndEnd();
	if (Key.IsEmpty())
	{
		Problems.Add(TEXT("section with an empty namespace ignored"));
		return;
	}
	if (State->HasField(Key))
	{
		Problems.Add(FString::Printf(TEXT("state.%s set twice; the last section wins"), *Key));
	}
	State->SetObjectField(Key, Section);
}

bool FPlaytestContext::AddAttachment(const FString& Name, TArray<uint8>&& Bytes, bool bText)
{
	if (!IsValidAttachmentName(Name))
	{
		Problems.Add(FString::Printf(TEXT("attachment '%s' refused: names are [a-z0-9_.-]{1,64}, not reserved"), *Name.Left(80)));
		return false;
	}
	for (const FPlaytestAttachment& Existing : Attachments)
	{
		if (Existing.Name == Name)
		{
			Problems.Add(FString::Printf(TEXT("attachment '%s' refused: added twice"), *Name));
			return false;
		}
	}
	FPlaytestAttachment& Attachment = Attachments.AddDefaulted_GetRef();
	Attachment.Name = Name;
	Attachment.Bytes = MoveTemp(Bytes);
	Attachment.bText = bText;
	return true;
}

bool FPlaytestContext::AddTextAttachment(const FString& Name, const FString& Text)
{
	const FString Clean = PlaytestPrivacy::ScrubText(Text);
	FTCHARToUTF8 Utf8(*Clean);
	TArray<uint8> Bytes((const uint8*)Utf8.Get(), Utf8.Length());
	return AddAttachment(Name, MoveTemp(Bytes), true);
}
