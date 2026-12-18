#include "PlaytestFeedbackStyle.h"
#include "Brushes/SlateColorBrush.h"
#include "Brushes/SlateRoundedBoxBrush.h"
#include "Styling/CoreStyle.h"
#include "Styling/ISlateStyle.h"
#include "Styling/SlateStyle.h"
#include "Styling/SlateTypes.h"

namespace
{
	const ISlateStyle* GPlaytestStyleOverride = nullptr;

	FLinearColor Hex(const TCHAR* Token, float Alpha = 1.f)
	{
		return FLinearColor(FColor::FromHex(Token)).CopyWithNewOpacity(Alpha);
	}

	TUniquePtr<FSlateStyleSet> MakeDefaultStyle()
	{
		TUniquePtr<FSlateStyleSet> Style = MakeUnique<FSlateStyleSet>(TEXT("PlaytestFeedbackStyle"));

		const FLinearColor Panel = Hex(TEXT("15191F"), 0.98f);
		const FLinearColor Raised = Hex(TEXT("232A33"));
		const FLinearColor RaisedHover = Hex(TEXT("2E3742"));
		const FLinearColor Pressed = Hex(TEXT("1A2027"));
		const FLinearColor Line = Hex(TEXT("3A4452"));
		const FLinearColor Accent = Hex(TEXT("F2B33D"));
		const FLinearColor AccentHover = Hex(TEXT("FFC65C"));
		const FLinearColor Focus = Hex(TEXT("FFFFFF"));
		const FLinearColor Text = Hex(TEXT("ECEFF4"));
		const FLinearColor Muted = Hex(TEXT("AEB7C4"));
		const FLinearColor OnAccent = Hex(TEXT("15191F"));

		Style->Set("PF.Text", Text);
		Style->Set("PF.Text.Muted", Muted);
		Style->Set("PF.Text.OnAccent", OnAccent);
		Style->Set("PF.Accent", Accent);
		Style->Set("PF.Focus", Focus);

		Style->Set("PF.Backdrop", new FSlateColorBrush(Hex(TEXT("000000"), 0.62f)));
		Style->Set("PF.Panel", new FSlateRoundedBoxBrush(Panel, 10.f, Line, 1.f));
		Style->Set("PF.Row", new FSlateRoundedBoxBrush(FLinearColor::Transparent, 8.f, FLinearColor::Transparent, 2.f));
		Style->Set("PF.Row.Focused", new FSlateRoundedBoxBrush(Hex(TEXT("FFFFFF"), 0.04f), 8.f, Focus, 3.f));
		Style->Set("PF.Chip", new FSlateRoundedBoxBrush(Raised, 6.f, Line, 1.f));
		Style->Set("PF.Chip.Hovered", new FSlateRoundedBoxBrush(RaisedHover, 6.f, Line, 1.f));
		Style->Set("PF.Chip.Selected", new FSlateRoundedBoxBrush(Accent, 6.f, AccentHover, 1.f));
		Style->Set("PF.Button", new FSlateRoundedBoxBrush(Raised, 6.f, Line, 1.f));
		Style->Set("PF.Button.Hovered", new FSlateRoundedBoxBrush(RaisedHover, 6.f, Line, 1.f));
		Style->Set("PF.Button.Pressed", new FSlateRoundedBoxBrush(Pressed, 6.f, Line, 1.f));
		Style->Set("PF.Button.Primary", new FSlateRoundedBoxBrush(Accent, 6.f, AccentHover, 1.f));
		Style->Set("PF.Button.Primary.Hovered", new FSlateRoundedBoxBrush(AccentHover, 6.f, AccentHover, 1.f));
		Style->Set("PF.Field", new FSlateRoundedBoxBrush(Hex(TEXT("0E1116")), 6.f, Line, 1.f));
		Style->Set("PF.Field.Focused", new FSlateRoundedBoxBrush(Hex(TEXT("0E1116")), 6.f, Accent, 2.f));
		Style->Set("PF.Thumb.Empty", new FSlateRoundedBoxBrush(Hex(TEXT("0E1116")), 4.f, Line, 1.f));

		const auto TextStyle = [&Style](const ANSICHAR* Key, const TCHAR* Typeface, float Size, const FLinearColor& Color)
		{
			FTextBlockStyle Block = FTextBlockStyle()
				.SetFont(FCoreStyle::GetDefaultFontStyle(FName(Typeface), Size))
				.SetColorAndOpacity(FSlateColor(Color));
			Style->Set(Key, Block);
		};
		TextStyle("PF.Text.Title", TEXT("Bold"), 30.f, Text);
		TextStyle("PF.Text.Label", TEXT("Bold"), 18.f, Muted);
		TextStyle("PF.Text.Body", TEXT("Regular"), 20.f, Text);
		TextStyle("PF.Text.Small", TEXT("Regular"), FPlaytestFeedbackStyle::MinFontSize, Muted);
		return Style;
	}

	const FSlateStyleSet& DefaultStyle()
	{
		static TUniquePtr<FSlateStyleSet> Style = MakeDefaultStyle();
		return *Style;
	}
}

void FPlaytestFeedbackStyle::Set(const FSlateStyleSet& Override)
{
	GPlaytestStyleOverride = &Override;
}

void FPlaytestFeedbackStyle::Reset()
{
	GPlaytestStyleOverride = nullptr;
}

const ISlateStyle& FPlaytestFeedbackStyle::GetDefault()
{
	return DefaultStyle();
}

const FSlateBrush* FPlaytestFeedbackStyle::Brush(FName Key)
{
	if (GPlaytestStyleOverride)
	{
		if (const FSlateBrush* Found = GPlaytestStyleOverride->GetOptionalBrush(Key, nullptr, nullptr))
		{
			return Found;
		}
	}
	return DefaultStyle().GetBrush(Key);
}

FLinearColor FPlaytestFeedbackStyle::Color(FName Key)
{
	const FLinearColor& Fallback = DefaultStyle().GetColor(Key);
	return GPlaytestStyleOverride ? GPlaytestStyleOverride->GetColor(Key, nullptr, Fallback) : Fallback;
}

const FTextBlockStyle& FPlaytestFeedbackStyle::Text(FName Key)
{
	if (GPlaytestStyleOverride && GPlaytestStyleOverride->HasWidgetStyle<FTextBlockStyle>(Key))
	{
		return GPlaytestStyleOverride->GetWidgetStyle<FTextBlockStyle>(Key);
	}
	return DefaultStyle().GetWidgetStyle<FTextBlockStyle>(Key);
}

FSlateFontInfo FPlaytestFeedbackStyle::Font(FName TextStyleKey)
{
	FSlateFontInfo Info = Text(TextStyleKey).Font;
	Info.Size = FMath::Max(Info.Size, MinFontSize);
	return Info;
}
