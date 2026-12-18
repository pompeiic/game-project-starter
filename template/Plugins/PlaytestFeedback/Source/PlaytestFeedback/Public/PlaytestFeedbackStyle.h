#pragma once

#include "CoreMinimal.h"
#include "Fonts/SlateFontInfo.h"
#include "Styling/SlateColor.h"

class ISlateStyle;
class FSlateStyleSet;
struct FSlateBrush;
struct FTextBlockStyle;

/**
 * Colours, brushes and text styles of the feedback dialog and quick note. A game overrides any subset with
 * Set(MyStyleSet): every lookup tries the override first and falls back to the built-in default.
 *
 * Keys (override any of them):
 *   Brushes:     PF.Backdrop, PF.Panel, PF.Row, PF.Row.Focused, PF.Chip, PF.Chip.Hovered, PF.Chip.Selected,
 *                PF.Button, PF.Button.Hovered, PF.Button.Primary, PF.Button.Primary.Hovered, PF.Button.Pressed,
 *                PF.Field, PF.Field.Focused, PF.Thumb.Empty
 *   Colors:      PF.Text, PF.Text.Muted, PF.Text.OnAccent, PF.Accent, PF.Focus
 *   Text styles: PF.Text.Title, PF.Text.Label, PF.Text.Body, PF.Text.Small (FTextBlockStyle)
 * Body text is 18 pt at the 1080p reference (scaled by the game's DPI curve); nothing is smaller than that.
 */
class PLAYTESTFEEDBACK_API FPlaytestFeedbackStyle
{
public:
	/** Uses Override first for every key. The caller keeps Override alive until Reset() (or another Set). Game thread. */
	static void Set(const FSlateStyleSet& Override);
	/** Back to the built-in style only. */
	static void Reset();

	/** The built-in style (created on first use). */
	static const ISlateStyle& GetDefault();

	static const FSlateBrush* Brush(FName Key);
	static FLinearColor Color(FName Key);
	static const FTextBlockStyle& Text(FName Key);
	static FSlateFontInfo Font(FName TextStyleKey);

	/** Smallest font size the dialog uses at the 1080p reference. */
	static constexpr float MinFontSize = 18.f;
};
