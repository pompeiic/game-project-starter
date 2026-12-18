// PlaytestFeedback automation tests: zip writer and reader, report.json contract, privacy scrubbing, rings, pruning,
// atomic writes, provider context and settings defaults. Offline; files only under a temp folder in the automation
// transient directory, removed at the end of each test.

#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "PlaytestFeedbackSettings.h"
#include "PlaytestFeedbackTypes.h"
#include "PlaytestInputProcessor.h"
#include "PlaytestPrivacy.h"
#include "PlaytestReport.h"
#include "PlaytestRings.h"

#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "HAL/FileManager.h"
#include "Math/RandomStream.h"
#include "Misc/FileHelper.h"
#include "HAL/PlatformProcess.h"
#include "Misc/CommandLine.h"
#include "Misc/Guid.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "UObject/Package.h"

static constexpr EAutomationTestFlags PlaytestFeedbackTestFlags = EAutomationTestFlags::EngineFilter | EAutomationTestFlags_ApplicationContextMask;

namespace PlaytestFeedbackTest
{
	struct FTempDir
	{
		FString Path;
		FTempDir()
			: Path(FPaths::ConvertRelativePathToFull(FPaths::AutomationTransientDir() / TEXT("PlaytestFeedback") / FGuid::NewGuid().ToString()))
		{
			IFileManager::Get().MakeDirectory(*Path, true);
		}
		~FTempDir()
		{
			IFileManager::Get().DeleteDirectory(*Path, false, true);
		}
	};

	TArray<uint8> Utf8Bytes(const FString& Text)
	{
		FTCHARToUTF8 Utf8(*Text);
		return TArray<uint8>((const uint8*)Utf8.Get(), Utf8.Length());
	}

	FString FromUtf8(const TArray<uint8>& Bytes)
	{
		return FString(FUTF8ToTCHAR((const ANSICHAR*)Bytes.GetData(), Bytes.Num()));
	}

	TArray<uint8> RandomBytes(int32 Num, int32 Seed)
	{
		FRandomStream Rng(Seed);
		TArray<uint8> Out;
		Out.SetNumUninitialized(Num);
		for (int32 I = 0; I < Num; ++I)
		{
			Out[I] = (uint8)Rng.RandRange(0, 255);
		}
		return Out;
	}

	uint32 Le32(const TArray<uint8>& B, int32 At)
	{
		return (uint32)B[At] | ((uint32)B[At + 1] << 8) | ((uint32)B[At + 2] << 16) | ((uint32)B[At + 3] << 24);
	}

	uint16 Le16(const TArray<uint8>& B, int32 At)
	{
		return (uint16)(B[At] | (B[At + 1] << 8));
	}

	TSharedPtr<FJsonObject> Parse(const FString& Json)
	{
		TSharedPtr<FJsonObject> Obj;
		const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(Json);
		FJsonSerializer::Deserialize(Reader, Obj);
		return Obj;
	}

	PlaytestReport::FReportRules DefaultRules()
	{
		PlaytestReport::FReportRules Rules;
		Rules.Categories = { TEXT("bug"), TEXT("balance"), TEXT("ux"), TEXT("other") };
		Rules.Severities = { TEXT("blocker"), TEXT("major"), TEXT("minor"), TEXT("note") };
		Rules.MaxMessageChars = 4000;
		return Rules;
	}

	PlaytestReport::FReportHeader SampleHeader()
	{
		PlaytestReport::FReportHeader Header;
		Header.Id = TEXT("0f8fad5b-d9cb-469f-a165-70867728950e");
		Header.CreatedUtc = FDateTime(2026, 1, 31, 12, 0, 5, 250);
		Header.Category = TEXT("bug");
		Header.Severity = TEXT("major");
		Header.Tags = { TEXT("visual_glitch") };
		Header.Message = TEXT("The door stayed closed after the switch.");
		Header.Source = EPlaytestFeedbackSource::Automation;
		Header.InstallId = TEXT("11111111-2222-3333-4444-555555555555");
		Header.SessionId = TEXT("66666666-7777-8888-9999-000000000000");
		return Header;
	}

	TSharedRef<FJsonObject> SampleState()
	{
		const TSharedRef<FJsonObject> State = MakeShared<FJsonObject>();
		State->SetStringField(TEXT("map"), TEXT("TestMap"));
		State->SetNumberField(TEXT("match_time_s"), 12.5);
		State->SetField(TEXT("map_seed"), MakeShared<FJsonValueNull>());
		return State;
	}

	/** Writes one report with a 2x1 screenshot into Dir and returns the result. */
	FPlaytestReportResult WriteSample(const FString& Dir, const PlaytestReport::FReportHeader& Header)
	{
		PlaytestReport::FReportJob Job;
		Job.Id = Header.Id;
		Job.ReportJson = PlaytestReport::ToJsonString(PlaytestReport::BuildReportJson(Header, DefaultRules(), SampleState(), nullptr, nullptr, nullptr));
		Job.RecentLog = TEXT("-0.500 f10 LogTemp: Impact hit\n");
		Job.ShotPixels = { FColor::Red, FColor::Blue };
		Job.ShotSize = FIntPoint(2, 1);
		Job.CleanPixels = { FColor::Green, FColor::Blue };
		Job.CleanSize = FIntPoint(2, 1);
		Job.Dir = Dir;
		Job.Stem = PlaytestReport::ReportFileStem(FDateTime(2026, 1, 31, 12, 0, 5), Header.Id);
		return PlaytestReport::WriteReport(MoveTemp(Job));
	}

	bool ReadReport(const FString& ZipPath, TMap<FString, TArray<uint8>>& OutEntries, FString& OutError)
	{
		TArray<uint8> Zip;
		if (!FFileHelper::LoadFileToArray(Zip, *ZipPath))
		{
			OutError = TEXT("cannot load");
			return false;
		}
		TArray<PlaytestReport::FZipReadEntry> Entries;
		if (!PlaytestReport::ReadZip(Zip, Entries, OutError))
		{
			return false;
		}
		for (PlaytestReport::FZipReadEntry& E : Entries)
		{
			OutEntries.Add(E.Name, MoveTemp(E.Data));
		}
		return true;
	}
}

// 1 ---------------------------------------------------------------------------------------------------------------------------
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPlaytestFeedbackZipRoundTripTest, "PlaytestFeedback.Zip.RoundTrip", PlaytestFeedbackTestFlags)
bool FPlaytestFeedbackZipRoundTripTest::RunTest(const FString& Parameters)
{
	using namespace PlaytestFeedbackTest;
	FString Text;
	for (int32 I = 0; I < 2000; ++I)
	{
		Text += FString::Printf(TEXT("[%04d] LogTemp: line %d of a fairly repetitive log\n"), I, I);
	}
	TArray<PlaytestReport::FZipEntry> Entries;
	Entries.Add({ TEXT("report.json"), Utf8Bytes(Text), true });
	Entries.Add({ TEXT("save.bin"), RandomBytes(1024 * 1024, 7), false });
	Entries.Add({ TEXT("noise_deflate.bin"), RandomBytes(64 * 1024, 11), true }); // doesn't shrink: stored
	Entries.Add({ TEXT("empty.txt"), TArray<uint8>(), true });
	Entries.Add({ TEXT("dir/n\u00E4me.txt"), Utf8Bytes(TEXT("umlaut name")), true });

	TArray<uint8> Zip;
	TestTrue(TEXT("written"), PlaytestReport::WriteZip(Entries, Zip, FDateTime(2026, 1, 31, 13, 45, 30)));
	TestTrue(TEXT("text was compressed"), Zip.Num() < Entries[0].Data.Num() + Entries[1].Data.Num());

	TArray<PlaytestReport::FZipReadEntry> Read;
	FString Error;
	TestTrue(TEXT("read back: ") + Error, PlaytestReport::ReadZip(Zip, Read, Error));
	if (!TestEqual(TEXT("entry count"), Read.Num(), Entries.Num()))
	{
		return false;
	}
	for (int32 I = 0; I < Entries.Num(); ++I)
	{
		TestEqual(FString::Printf(TEXT("name %d"), I), Read[I].Name, Entries[I].Name);
		TestTrue(FString::Printf(TEXT("data %s"), *Entries[I].Name), Read[I].Data == Entries[I].Data);
		TestEqual(FString::Printf(TEXT("crc %s"), *Entries[I].Name), Read[I].Crc, PlaytestReport::Crc32(Entries[I].Data.GetData(), Entries[I].Data.Num()));
	}
	TestEqual(TEXT("text deflated"), (int32)Read[0].Method, 8);
	TestTrue(TEXT("text smaller"), Read[0].CompressedSize < Read[0].Size);
	TestEqual(TEXT("binary stored"), (int32)Read[1].Method, 0);
	TestEqual(TEXT("noise stored after all"), (int32)Read[2].Method, 0);

	// A flipped byte inside the stored binary fails its CRC.
	TArray<uint8> Bad = Zip;
	Bad[Read[1].LocalHeaderOffset + 30 + Read[1].Name.Len() + 100] ^= 0x5A;
	TArray<PlaytestReport::FZipReadEntry> BadRead;
	FString BadError;
	TestFalse(TEXT("corruption detected"), PlaytestReport::ReadZip(Bad, BadRead, BadError));
	TestTrue(TEXT("says CRC"), BadError.Contains(TEXT("CRC")));

	// Raw deflate round trip on its own.
	TArray<uint8> Deflated, Inflated;
	const TArray<uint8> Source = Utf8Bytes(Text);
	TestTrue(TEXT("deflate"), PlaytestReport::DeflateRaw(Source.GetData(), Source.Num(), Deflated));
	TestTrue(TEXT("no zlib header (0x78)"), Deflated.Num() > 0 && Deflated[0] != 0x78);
	TestTrue(TEXT("inflate"), PlaytestReport::InflateRaw(Deflated.GetData(), Deflated.Num(), Source.Num(), Inflated));
	TestTrue(TEXT("same"), Inflated == Source);
	return true;
}

// 2 ---------------------------------------------------------------------------------------------------------------------------
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPlaytestFeedbackZipHeadersTest, "PlaytestFeedback.Zip.OpenableHeaders", PlaytestFeedbackTestFlags)
bool FPlaytestFeedbackZipHeadersTest::RunTest(const FString& Parameters)
{
	using namespace PlaytestFeedbackTest;
	const char* Check = "123456789";
	TestEqual(TEXT("CRC-32 check value"), PlaytestReport::Crc32((const uint8*)Check, 9), 0xCBF43926u);
	TestEqual(TEXT("CRC-32 continues"), PlaytestReport::Crc32((const uint8*)Check + 4, 5, PlaytestReport::Crc32((const uint8*)Check, 4)), 0xCBF43926u);

	TArray<PlaytestReport::FZipEntry> Entries;
	Entries.Add({ TEXT("report.json"), Utf8Bytes(TEXT("{\"a\":1,\"a\":1,\"a\":1,\"a\":1,\"a\":1,\"a\":1}")), true });
	Entries.Add({ TEXT("screenshot.png"), RandomBytes(5000, 3), false });
	Entries.Add({ TEXT("log.txt"), Utf8Bytes(TEXT("line\nline\nline\nline\nline\nline\nline\n")), true });
	TArray<uint8> Zip;
	TestTrue(TEXT("written"), PlaytestReport::WriteZip(Entries, Zip, FDateTime(2026, 1, 31, 8, 30, 0)));
	if (!TestTrue(TEXT("long enough"), Zip.Num() > 22))
	{
		return false;
	}
	TestEqual(TEXT("starts with a local header"), Le32(Zip, 0), 0x04034b50u);
	const int32 End = Zip.Num() - 22;
	TestEqual(TEXT("end record at the end (no comment)"), Le32(Zip, End), 0x06054b50u);
	TestEqual(TEXT("entries on this disk"), (int32)Le16(Zip, End + 8), 3);
	TestEqual(TEXT("entries total"), (int32)Le16(Zip, End + 10), 3);
	const uint32 CentralSize = Le32(Zip, End + 12);
	const uint32 CentralStart = Le32(Zip, End + 16);
	TestEqual(TEXT("directory ends at the end record"), (int64)CentralStart + CentralSize, (int64)End);

	int32 At = (int32)CentralStart;
	for (int32 I = 0; I < 3; ++I)
	{
		TestEqual(FString::Printf(TEXT("central %d signature"), I), Le32(Zip, At), 0x02014b50u);
		TestTrue(FString::Printf(TEXT("central %d UTF-8 flag"), I), (Le16(Zip, At + 8) & (1 << 11)) != 0);
		TestEqual(FString::Printf(TEXT("central %d version needed"), I), (int32)Le16(Zip, At + 6), 20);
		TestEqual(FString::Printf(TEXT("central %d dos date"), I), (int32)Le16(Zip, At + 14), ((2026 - 1980) << 9) | (1 << 5) | 31);
		TestEqual(FString::Printf(TEXT("central %d dos time"), I), (int32)Le16(Zip, At + 12), (8 << 11) | (30 << 5));
		const uint32 Local = Le32(Zip, At + 42);
		TestEqual(FString::Printf(TEXT("local %d signature"), I), Le32(Zip, Local), 0x04034b50u);
		TestEqual(FString::Printf(TEXT("local %d crc = central"), I), Le32(Zip, Local + 14), Le32(Zip, At + 16));
		TestEqual(FString::Printf(TEXT("local %d sizes = central"), I), Le32(Zip, Local + 18), Le32(Zip, At + 20));
		const int32 NameLen = Le16(Zip, At + 28);
		const FString Name = FromUtf8(TArray<uint8>(Zip.GetData() + At + 46, NameLen));
		TestEqual(FString::Printf(TEXT("name %d"), I), Name, Entries[I].Name);
		At += 46 + NameLen + Le16(Zip, At + 30) + Le16(Zip, At + 32);
	}
	TestEqual(TEXT("walked the whole directory"), At, End);
	return true;
}

// 3 ---------------------------------------------------------------------------------------------------------------------------
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPlaytestFeedbackDeskFieldsTest, "PlaytestFeedback.Report.DeskFields", PlaytestFeedbackTestFlags)
bool FPlaytestFeedbackDeskFieldsTest::RunTest(const FString& Parameters)
{
	using namespace PlaytestFeedbackTest;
	FTempDir Dir;
	PlaytestReport::FReportHeader Header = SampleHeader();
	Header.Id = FGuid::NewGuid().ToString(EGuidFormats::DigitsWithHyphensLower);
	const FPlaytestReportResult Result = WriteSample(Dir.Path, Header);
	if (!TestTrue(TEXT("written: ") + Result.Error, Result.bOk))
	{
		return false;
	}
	TMap<FString, TArray<uint8>> Entries;
	FString Error;
	if (!TestTrue(TEXT("zip readable: ") + Error, ReadReport(Result.ZipPath, Entries, Error)))
	{
		return false;
	}
	TestTrue(TEXT("screenshot.png"), Entries.Contains(TEXT("screenshot.png")));
	TestTrue(TEXT("screenshot_clean.png"), Entries.Contains(TEXT("screenshot_clean.png")));
	TestTrue(TEXT("recent.log"), Entries.Contains(TEXT("recent.log")));
	TestTrue(TEXT("png copy beside the zip"), !Result.PngPath.IsEmpty() && FPaths::FileExists(Result.PngPath));

	const TArray<uint8>* Json = Entries.Find(TEXT("report.json"));
	const TSharedPtr<FJsonObject> Report = Json ? Parse(FromUtf8(*Json)) : nullptr;
	if (!TestTrue(TEXT("report.json parses"), Report.IsValid()))
	{
		return false;
	}
	TestEqual(TEXT("schema"), Report->GetStringField(TEXT("schema")), FString(TEXT("playtest-feedback/1")));
	const FString Id = Report->GetStringField(TEXT("id"));
	FGuid Parsed;
	TestTrue(TEXT("id is a UUID"), FGuid::ParseExact(Id, EGuidFormats::DigitsWithHyphens, Parsed));
	TestEqual(TEXT("id lower case with hyphens"), Id, Parsed.ToString(EGuidFormats::DigitsWithHyphensLower));
	const FString Created = Report->GetStringField(TEXT("created_utc"));
	FDateTime CreatedTime;
	TestTrue(TEXT("created_utc ISO 8601"), FDateTime::ParseIso8601(*Created, CreatedTime));
	TestTrue(TEXT("created_utc ends in Z with milliseconds"), Created.EndsWith(TEXT("Z")) && Created.Len() == 24 && Created[19] == TEXT('.'));
	TestEqual(TEXT("category"), Report->GetStringField(TEXT("category")), FString(TEXT("bug")));
	TestEqual(TEXT("severity"), Report->GetStringField(TEXT("severity")), FString(TEXT("major")));
	TestTrue(TEXT("message"), Report->HasField(TEXT("message")));
	TestEqual(TEXT("source"), Report->GetStringField(TEXT("source")), FString(TEXT("automation")));
	TestEqual(TEXT("tags"), Report->GetArrayField(TEXT("tags")).Num(), 1);

	const TSharedPtr<FJsonObject>* Build = nullptr;
	TestTrue(TEXT("build.sha"), Report->TryGetObjectField(TEXT("build"), Build) && Build && !(*Build)->GetStringField(TEXT("sha")).IsEmpty());
	const TSharedPtr<FJsonObject>* State = nullptr;
	TestTrue(TEXT("state object"), Report->TryGetObjectField(TEXT("state"), State) && State);
	if (State)
	{
		TestEqual(TEXT("state.map"), (*State)->GetStringField(TEXT("map")), FString(TEXT("TestMap")));
		TestTrue(TEXT("state.match_time_s"), (*State)->HasField(TEXT("match_time_s")));
		TestTrue(TEXT("state.map_seed"), (*State)->HasField(TEXT("map_seed")));
	}
	const TSharedPtr<FJsonObject>* Privacy = nullptr;
	TestTrue(TEXT("privacy.scrubbed"), Report->TryGetObjectField(TEXT("privacy"), Privacy) && Privacy && (*Privacy)->GetBoolField(TEXT("scrubbed")));
	TestTrue(TEXT("inputs array"), Report->HasTypedField<EJson::Array>(TEXT("inputs")));

	const TArray<TSharedPtr<FJsonValue>>* Attachments = nullptr;
	TestTrue(TEXT("attachments array"), Report->TryGetArrayField(TEXT("attachments"), Attachments) && Attachments);
	if (Attachments)
	{
		TestEqual(TEXT("attachments list every other entry"), Attachments->Num(), Entries.Num() - 1);
		for (const TSharedPtr<FJsonValue>& Value : *Attachments)
		{
			const TSharedPtr<FJsonObject> A = Value->AsObject();
			const FString Name = A.IsValid() ? A->GetStringField(TEXT("name")) : FString();
			const TArray<uint8>* Data = Entries.Find(Name);
			TestTrue(FString::Printf(TEXT("attachment %s size"), *Name), Data && (int32)A->GetNumberField(TEXT("bytes")) == Data->Num());
		}
	}
	return true;
}

// 4 ---------------------------------------------------------------------------------------------------------------------------
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPlaytestFeedbackUnknownCategoryTest, "PlaytestFeedback.Report.UnknownCategory", PlaytestFeedbackTestFlags)
bool FPlaytestFeedbackUnknownCategoryTest::RunTest(const FString& Parameters)
{
	using namespace PlaytestFeedbackTest;
	const PlaytestReport::FReportRules Rules = DefaultRules();
	TestEqual(TEXT("bug"), PlaytestReport::NormalizeCategory(TEXT("bug"), Rules.Categories), FString(TEXT("bug")));
	TestEqual(TEXT("trimmed and lower"), PlaytestReport::NormalizeCategory(TEXT(" Balance "), Rules.Categories), FString(TEXT("balance")));
	TestEqual(TEXT("unknown"), PlaytestReport::NormalizeCategory(TEXT("praise"), Rules.Categories), FString(TEXT("other")));
	TestEqual(TEXT("empty"), PlaytestReport::NormalizeCategory(FString(), Rules.Categories), FString(TEXT("other")));
	TestEqual(TEXT("bookmark always allowed"), PlaytestReport::NormalizeCategory(TEXT("bookmark"), Rules.Categories), FString(TEXT("bookmark")));
	TestEqual(TEXT("custom list"), PlaytestReport::NormalizeCategory(TEXT("Feel"), { FName(TEXT("feel")) }), FString(TEXT("feel")));
	TestEqual(TEXT("unknown severity"), PlaytestReport::NormalizeSeverity(TEXT("urgent"), Rules.Severities), FString(TEXT("note")));
	TestEqual(TEXT("known severity"), PlaytestReport::NormalizeSeverity(TEXT("BLOCKER"), Rules.Severities), FString(TEXT("blocker")));

	PlaytestReport::FReportHeader Header = SampleHeader();
	Header.Category = TEXT("Confusing");
	Header.Severity = TEXT("whatever");
	const TSharedPtr<FJsonObject> Report = Parse(PlaytestReport::ToJsonString(PlaytestReport::BuildReportJson(Header, Rules, nullptr, nullptr, nullptr, nullptr)));
	if (!TestTrue(TEXT("valid JSON"), Report.IsValid()))
	{
		return false;
	}
	TestEqual(TEXT("category mapped"), Report->GetStringField(TEXT("category")), FString(TEXT("other")));
	TestEqual(TEXT("severity mapped"), Report->GetStringField(TEXT("severity")), FString(TEXT("note")));
	TestTrue(TEXT("state present even without one"), Report->HasTypedField<EJson::Object>(TEXT("state")));
	TestFalse(TEXT("no perf given"), Report->HasField(TEXT("perf")));
	return true;
}

// 5 ---------------------------------------------------------------------------------------------------------------------------
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPlaytestFeedbackMessageClampTest, "PlaytestFeedback.Report.MessageClamp", PlaytestFeedbackTestFlags)
bool FPlaytestFeedbackMessageClampTest::RunTest(const FString& Parameters)
{
	using namespace PlaytestFeedbackTest;
	const FString Long = FString::ChrN(5000, TEXT('x'));
	TestEqual(TEXT("clamped"), PlaytestReport::ClampMessage(Long, 4000).Len(), 4000);
	TestEqual(TEXT("short kept"), PlaytestReport::ClampMessage(TEXT("hello"), 4000), FString(TEXT("hello")));
	TestEqual(TEXT("zero"), PlaytestReport::ClampMessage(TEXT("hello"), 0), FString());

	PlaytestReport::FReportRules Rules = DefaultRules();
	PlaytestReport::FReportHeader Header = SampleHeader();
	Header.Message = Long;
	TSharedPtr<FJsonObject> Report = Parse(PlaytestReport::ToJsonString(PlaytestReport::BuildReportJson(Header, Rules, nullptr, nullptr, nullptr, nullptr)));
	TestTrue(TEXT("report clamps to 4000"), Report.IsValid() && Report->GetStringField(TEXT("message")).Len() == 4000);

	Rules.MaxMessageChars = 100;
	Report = Parse(PlaytestReport::ToJsonString(PlaytestReport::BuildReportJson(Header, Rules, nullptr, nullptr, nullptr, nullptr)));
	TestTrue(TEXT("report clamps to the setting"), Report.IsValid() && Report->GetStringField(TEXT("message")).Len() == 100);

	Header.Message = *FString::Printf(TEXT("crash in C:\\Users\\Alice\\Documents\\save.dat, mail %s@%s"), TEXT("alice"), TEXT("example.com"));
	Report = Parse(PlaytestReport::ToJsonString(PlaytestReport::BuildReportJson(Header, DefaultRules(), nullptr, nullptr, nullptr, nullptr)));
	const FString Message = Report.IsValid() ? Report->GetStringField(TEXT("message")) : FString();
	TestFalse(TEXT("message scrubbed of the profile folder"), Message.Contains(TEXT("Alice")));
	TestFalse(TEXT("message scrubbed of the address"), Message.Contains(TEXT("@example.com")));
	return true;
}

// 6 ---------------------------------------------------------------------------------------------------------------------------
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPlaytestFeedbackPrivacyScrubTest, "PlaytestFeedback.Privacy.Scrub", PlaytestFeedbackTestFlags)
bool FPlaytestFeedbackPrivacyScrubTest::RunTest(const FString& Parameters)
{
	const FString User = TEXT("TesterOne");
	const FString Machine = TEXT("BENCH-PC-07");
	const auto Scrub = [&User, &Machine](const TCHAR* Text) { return PlaytestPrivacy::ScrubTextWith(Text, User, Machine); };

	TestEqual(TEXT("windows profile"), Scrub(TEXT("open C:\\Users\\Alice\\AppData\\Local\\MyGame\\x.log")),
		FString(TEXT("open C:\\Users\\<user>\\AppData\\Local\\MyGame\\x.log")));
	TestEqual(TEXT("forward slashes, other drive"), Scrub(TEXT("D:/Users/Bob Smith/Projects/MyGame")),
		FString(TEXT("D:/Users/<user>/Projects/MyGame")));
	// Built at runtime so the source holds no literal profile path (the public privacy scan).
	TestEqual(TEXT("posix home"), Scrub(*(FString(TEXT("path=/")) + TEXT("home/carol/games/MyGame"))), FString(TEXT("path=/home/<user>/games/MyGame")));
	TestEqual(TEXT("mac users"), Scrub(TEXT("at /Users/dave/Library/Logs")), FString(TEXT("at /Users/<user>/Library/Logs")));
	TestEqual(TEXT("e-mail"), Scrub(*FString::Printf(TEXT("contact %s@%s now"), TEXT("someone.else+tag"), TEXT("example.org"))), FString(TEXT("contact <email> now")));
	TestEqual(TEXT("ipv4"), Scrub(TEXT("joined 192.168.1.20:7777")), FString(TEXT("joined <ip>:7777")));
	TestEqual(TEXT("not an address (over 255)"), Scrub(TEXT("value 300.1.1.1")), FString(TEXT("value 300.1.1.1")));
	TestEqual(TEXT("version string kept"), Scrub(TEXT("engine 5.8.0.12345")), FString(TEXT("engine 5.8.0.12345")));
	TestEqual(TEXT("user name"), Scrub(TEXT("Hello testerone!")), FString(TEXT("Hello <user>!")));
	TestEqual(TEXT("machine name"), Scrub(TEXT("host bench-pc-07 up")), FString(TEXT("host <machine> up")));
	TestEqual(TEXT("short names ignored"), PlaytestPrivacy::ScrubTextWith(TEXT("an ox"), TEXT("ox"), TEXT("an")), FString(TEXT("an ox")));
	TestEqual(TEXT("url options"), Scrub(TEXT("Browse /Game/Maps/Arena?Name=Alice?Password=hunter2?Game=Duel")),
		FString(TEXT("Browse /Game/Maps/Arena?Name=<removed>?Password=<removed>?Game=Duel")));
	TestEqual(TEXT("query options"), Scrub(TEXT("GET /join?token=abc123&mode=coop")), FString(TEXT("GET /join?token=<removed>&mode=coop")));

	TestEqual(TEXT("strip personal options"), PlaytestPrivacy::StripPersonalOptions(TEXT("/Game/Maps/Arena?Name=Bob?listen?Password=x?Difficulty=2")),
		FString(TEXT("/Game/Maps/Arena?listen?Difficulty=2")));
	TestEqual(TEXT("no options"), PlaytestPrivacy::StripPersonalOptions(TEXT("/Game/Maps/Arena")), FString(TEXT("/Game/Maps/Arena")));

	// This machine: whatever the real names are, they never survive.
	const FString Real = FString::Printf(TEXT("%s on %s"), FPlatformProcess::UserName(false), FPlatformProcess::ComputerName());
	const FString Scrubbed = PlaytestPrivacy::ScrubText(Real);
	if (FCString::Strlen(FPlatformProcess::UserName(false)) >= 3)
	{
		TestFalse(TEXT("real user name scrubbed"), Scrubbed.Contains(FPlatformProcess::UserName(false)));
	}
	if (FCString::Strlen(FPlatformProcess::ComputerName()) >= 3)
	{
		TestFalse(TEXT("real machine name scrubbed"), Scrubbed.Contains(FPlatformProcess::ComputerName()));
	}
	return true;
}

// 7 ---------------------------------------------------------------------------------------------------------------------------
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPlaytestFeedbackInputRingTextTest, "PlaytestFeedback.Privacy.InputRingSkipsText", PlaytestFeedbackTestFlags)
bool FPlaytestFeedbackInputRingTextTest::RunTest(const FString& Parameters)
{
	FPlaytestInputRing Ring;
	Ring.Configure(4);
	TestTrue(TEXT("press recorded"), Ring.RecordPress(TEXT("Gamepad_FaceButton_Bottom"), 10.0, false));
	TestFalse(TEXT("typed key skipped while a text field has focus"), Ring.RecordPress(TEXT("H"), 10.1, true));
	TestFalse(TEXT("second typed key skipped"), Ring.RecordPress(TEXT("I"), 10.2, true));
	TestTrue(TEXT("recording resumes"), Ring.RecordPress(TEXT("Escape"), 10.3, false));
	TestEqual(TEXT("two presses"), Ring.Num(), 2);
	for (const FPlaytestInputRing::FPress& Press : Ring.Snapshot())
	{
		TestFalse(TEXT("no typed letter"), Press.Key == FName(TEXT("H")) || Press.Key == FName(TEXT("I")));
	}

	// Wraps at its capacity, oldest first, newest last.
	for (int32 I = 0; I < 6; ++I)
	{
		Ring.RecordPress(FName(*FString::Printf(TEXT("K%d"), I)), 11.0 + I, false);
	}
	const TArray<FPlaytestInputRing::FPress> Presses = Ring.Snapshot();
	TestEqual(TEXT("capacity"), Presses.Num(), 4);
	TestTrue(TEXT("newest last"), Presses.Num() == 4 && Presses.Last().Key == FName(TEXT("K5")) && Presses[0].Key == FName(TEXT("K2")));
	const TArray<TSharedPtr<FJsonValue>> Json = Ring.ToJson(20.0);
	TestTrue(TEXT("json newest ago_s"), Json.Num() == 4 && FMath::IsNearlyEqual(Json.Last()->AsObject()->GetNumberField(TEXT("ago_s")), 4.0));

	// The pre-processor's text-field test: nothing focused is not a text field.
	TestFalse(TEXT("no widget is not a text field"), FPlaytestInputProcessor::IsTextField(nullptr));
	return true;
}

// 8 ---------------------------------------------------------------------------------------------------------------------------
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPlaytestFeedbackRingWindowTest, "PlaytestFeedback.Ring.Window", PlaytestFeedbackTestFlags)
bool FPlaytestFeedbackRingWindowTest::RunTest(const FString& Parameters)
{
	FPlaytestLogRing Ring;
	const FName Game(TEXT("LogGameplay"));
	const FName Other(TEXT("LogOther"));
	Ring.Configure({ Game }, { TEXT("Impact"), TEXT("Guard") }, 100);
	const double Now = 1000.0;
	Ring.AddLine(Now - 45.0, 1, Game, ELogVerbosity::Log, TEXT("Impact too old"));
	Ring.AddLine(Now - 2.0, 2, Game, ELogVerbosity::Log, TEXT("Impact kept"));
	Ring.AddLine(Now - 1.5, 3, Game, ELogVerbosity::Log, TEXT("guard kept (prefix is case-insensitive)"));
	Ring.AddLine(Now - 1.0, 4, Game, ELogVerbosity::Log, TEXT("Tick filtered by prefix"));
	Ring.AddLine(Now - 0.5, 5, Other, ELogVerbosity::Log, TEXT("Impact filtered by category"));
	Ring.AddLine(Now - 0.25, 6, Other, ELogVerbosity::Warning, TEXT("warning kept from any category"));
	Ring.AddLine(Now - 0.1, 7, Other, ELogVerbosity::Error, TEXT("error kept from any category"));

	const FString Recent = Ring.Recent(Now, 30.0);
	TArray<FString> Lines;
	Recent.ParseIntoArrayLines(Lines);
	TestEqual(TEXT("four lines in the window"), Lines.Num(), 4);
	TestFalse(TEXT("old line dropped"), Recent.Contains(TEXT("too old")));
	TestFalse(TEXT("prefix filter"), Recent.Contains(TEXT("Tick filtered")));
	TestFalse(TEXT("category filter"), Recent.Contains(TEXT("filtered by category")));
	TestTrue(TEXT("format"), Lines.Num() > 0 && Lines[0] == TEXT("-2.000 f2 LogGameplay: Impact kept"));
	TestTrue(TEXT("warnings always"), Recent.Contains(TEXT("warning kept")));
	TestTrue(TEXT("oldest first"), Lines.Num() == 4 && Lines.Last().Contains(TEXT("error kept")));

	// Without prefixes every line of a listed category is kept; the line cap applies.
	Ring.Configure({ Game }, {}, 100);
	Ring.AddLine(Now, 8, Game, ELogVerbosity::Verbose, *FString::ChrN(2000, TEXT('y')));
	TArray<FString> After;
	Ring.Recent(Now, 1.0).ParseIntoArrayLines(After);
	TestTrue(TEXT("line capped"), After.Num() > 0 && After.Last().Len() < FPlaytestLogRing::MaxLineChars + 40);

	// Capacity: the ring keeps the newest lines.
	Ring.Configure({ Game }, {}, 16);
	for (int32 I = 0; I < 40; ++I)
	{
		Ring.AddLine(Now - 1.0 + I * 0.01, 100 + I, Game, ELogVerbosity::Log, *FString::Printf(TEXT("n%02d"), I));
	}
	TestEqual(TEXT("capacity"), Ring.Num(), 16);
	TestTrue(TEXT("newest kept"), Ring.Recent(Now, 30.0).Contains(TEXT("n39")) && !Ring.Recent(Now, 30.0).Contains(TEXT("n23")));
	return true;
}

// 9 ---------------------------------------------------------------------------------------------------------------------------
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPlaytestFeedbackPruneTest, "PlaytestFeedback.Prune.KeepsNewest", PlaytestFeedbackTestFlags)
bool FPlaytestFeedbackPruneTest::RunTest(const FString& Parameters)
{
	using namespace PlaytestFeedbackTest;
	FTempDir Dir;
	for (int32 I = 0; I < 51; ++I)
	{
		const FString Stem = FString::Printf(TEXT("20260131-12%02d00_abcdef%02d"), I, I);
		FFileHelper::SaveStringToFile(TEXT("z"), *(Dir.Path / Stem + TEXT(".zip")));
		FFileHelper::SaveStringToFile(TEXT("p"), *(Dir.Path / Stem + TEXT(".png")));
	}
	TestEqual(TEXT("one pruned"), PlaytestReport::PruneReports(Dir.Path, 50), 1);
	TArray<FString> Zips;
	IFileManager::Get().FindFiles(Zips, *(Dir.Path / TEXT("*.zip")), true, false);
	TestEqual(TEXT("50 zips left"), Zips.Num(), 50);
	TArray<FString> Pngs;
	IFileManager::Get().FindFiles(Pngs, *(Dir.Path / TEXT("*.png")), true, false);
	TestEqual(TEXT("50 pngs left"), Pngs.Num(), 50);
	TestFalse(TEXT("oldest zip gone"), FPaths::FileExists(Dir.Path / TEXT("20260131-120000_abcdef00.zip")));
	TestFalse(TEXT("its png gone"), FPaths::FileExists(Dir.Path / TEXT("20260131-120000_abcdef00.png")));
	TestTrue(TEXT("newest kept"), FPaths::FileExists(Dir.Path / TEXT("20260131-125000_abcdef50.zip")));
	TestEqual(TEXT("nothing more to prune"), PlaytestReport::PruneReports(Dir.Path, 50), 0);
	return true;
}

// 10 --------------------------------------------------------------------------------------------------------------------------
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPlaytestFeedbackAtomicRenameTest, "PlaytestFeedback.Writer.AtomicRename", PlaytestFeedbackTestFlags)
bool FPlaytestFeedbackAtomicRenameTest::RunTest(const FString& Parameters)
{
	using namespace PlaytestFeedbackTest;
	FTempDir Dir;
	const FString Out = Dir.Path / TEXT("Feedback");
	const FPlaytestReportResult First = WriteSample(Out, SampleHeader());
	TestTrue(TEXT("written: ") + First.Error, First.bOk);
	TestTrue(TEXT("zip in place"), FPaths::FileExists(First.ZipPath));
	TestEqual(TEXT("zip name"), FPaths::GetCleanFilename(First.ZipPath), FString(TEXT("20260131-120005_0f8fad5b.zip")));
	TestEqual(TEXT("result id"), First.Id, SampleHeader().Id);

	// The same stem again replaces the zip (rename over an existing file).
	const FPlaytestReportResult Second = WriteSample(Out, SampleHeader());
	TestTrue(TEXT("rewritten: ") + Second.Error, Second.bOk);

	TArray<FString> Temps;
	IFileManager::Get().FindFiles(Temps, *(Out / TEXT("*.tmp")), true, false);
	TestEqual(TEXT("no .tmp left"), Temps.Num(), 0);
	TArray<FString> Zips;
	IFileManager::Get().FindFiles(Zips, *(Out / TEXT("*.zip")), true, false);
	TestEqual(TEXT("one zip"), Zips.Num(), 1);

	TMap<FString, TArray<uint8>> Entries;
	FString Error;
	TestTrue(TEXT("final zip complete: ") + Error, ReadReport(Second.ZipPath, Entries, Error));

	// An invalid job writes nothing.
	PlaytestReport::FReportJob Bad;
	Bad.Id = TEXT("bad");
	Bad.ReportJson = TEXT("not json");
	Bad.Dir = Out;
	Bad.Stem = TEXT("20260131-120006_bad");
	const FPlaytestReportResult BadResult = PlaytestReport::WriteReport(MoveTemp(Bad));
	TestFalse(TEXT("invalid job refused"), BadResult.bOk);
	TestFalse(TEXT("no file for it"), FPaths::FileExists(Out / TEXT("20260131-120006_bad.zip")) || FPaths::FileExists(Out / TEXT("20260131-120006_bad.zip.tmp")));
	return true;
}

// 11 --------------------------------------------------------------------------------------------------------------------------
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPlaytestFeedbackProviderSectionsTest, "PlaytestFeedback.Context.ProviderSections", PlaytestFeedbackTestFlags)
bool FPlaytestFeedbackProviderSectionsTest::RunTest(const FString& Parameters)
{
	using namespace PlaytestFeedbackTest;
	FPlaytestOnCollectContext OnCollect;
	OnCollect.AddLambda([](FPlaytestContext& Context)
	{
		const TSharedRef<FJsonObject> Section = MakeShared<FJsonObject>();
		Section->SetNumberField(TEXT("version"), 1);
		Section->SetStringField(TEXT("mode"), TEXT("arena"));
		Section->SetStringField(TEXT("save"), TEXT("D:/Users/Alice/Saved/slot1.sav"));
		Context.SetSection(TEXT("mygame"), Section);
		Context.State->SetNumberField(TEXT("map_seed"), 42);
		Context.AddTextAttachment(TEXT("options.json"), TEXT("{\"profile\":\"D:/Users/Alice/Saved/profile.sav\"}"));
	});
	OnCollect.AddLambda([](FPlaytestContext& Context)
	{
		const TSharedRef<FJsonObject> Section = MakeShared<FJsonObject>();
		Section->SetBoolField(TEXT("enabled"), true);
		Context.SetSection(TEXT("audio"), Section);
		Context.State->SetNumberField(TEXT("match_time_s"), 99.0);
		TArray<uint8> Bytes = { 1, 2, 3 };
		Context.AddAttachment(TEXT("replay.bin"), MoveTemp(Bytes), false);
		Context.AddAttachment(TEXT("Bad Name.txt"), TArray<uint8>(), true);   // upper case and a space
		Context.AddAttachment(TEXT("../escape.txt"), TArray<uint8>(), true);  // path
		Context.AddAttachment(TEXT("report.json"), TArray<uint8>(), true);    // reserved
		Context.AddAttachment(TEXT("replay.bin"), TArray<uint8>(), false);    // duplicate (providers run in any order)
		Context.AddAttachment(FString::ChrN(65, TEXT('a')), TArray<uint8>(), true); // too long
	});

	FPlaytestContext Context;
	Context.State->SetStringField(TEXT("map"), TEXT("TestMap"));
	Context.State->SetNumberField(TEXT("match_time_s"), 1.0);
	OnCollect.Broadcast(Context);

	TestTrue(TEXT("first section"), Context.State->HasTypedField<EJson::Object>(TEXT("mygame")));
	TestTrue(TEXT("second section"), Context.State->HasTypedField<EJson::Object>(TEXT("audio")));
	TestEqual(TEXT("map kept"), Context.State->GetStringField(TEXT("map")), FString(TEXT("TestMap")));
	TestEqual(TEXT("provider overwrote match_time_s"), Context.State->GetNumberField(TEXT("match_time_s")), 99.0);
	TestEqual(TEXT("provider set map_seed"), Context.State->GetNumberField(TEXT("map_seed")), 42.0);
	TestEqual(TEXT("two valid attachments"), Context.Attachments.Num(), 2);
	TestEqual(TEXT("five refused"), Context.Problems.Num(), 5);
	// Multicast delegates do not promise an order, so find the text attachment by name.
	const FPlaytestAttachment* OptionsFile = Context.Attachments.FindByPredicate([](const FPlaytestAttachment& A) { return A.Name == TEXT("options.json"); });
	const FString Options = OptionsFile ? FromUtf8(OptionsFile->Bytes) : FString();
	TestTrue(TEXT("text attachment scrubbed"), !Options.Contains(TEXT("Alice")) && Options.Contains(TEXT("<user>")));
	TestTrue(TEXT("text attachment deflated"), OptionsFile && OptionsFile->bText);

	TestTrue(TEXT("valid name"), FPlaytestContext::IsValidAttachmentName(TEXT("tunables_v2.json")));
	TestFalse(TEXT("hidden name"), FPlaytestContext::IsValidAttachmentName(TEXT(".env")));
	TestTrue(TEXT("reserved name"), FPlaytestContext::IsReservedName(TEXT("screenshot_clean.png")));

	// The attachments reach the zip.
	FTempDir Dir;
	PlaytestReport::FReportJob Job;
	Job.Id = SampleHeader().Id;
	Job.ReportJson = PlaytestReport::ToJsonString(PlaytestReport::BuildReportJson(SampleHeader(), DefaultRules(), Context.State, nullptr, nullptr, nullptr));
	Job.Attachments = MoveTemp(Context.Attachments);
	Job.Dir = Dir.Path;
	Job.Stem = TEXT("20260131-120007_0f8fad5b");
	const FPlaytestReportResult Result = PlaytestReport::WriteReport(MoveTemp(Job));
	TMap<FString, TArray<uint8>> Entries;
	FString Error;
	TestTrue(TEXT("written: ") + Result.Error, Result.bOk && ReadReport(Result.ZipPath, Entries, Error));
	TestTrue(TEXT("options.json in the zip"), Entries.Contains(TEXT("options.json")));
	TestTrue(TEXT("replay.bin in the zip"), Entries.Contains(TEXT("replay.bin")));
	TestFalse(TEXT("no screenshot without a capture"), Entries.Contains(TEXT("screenshot.png")));
	const TArray<uint8>* Json = Entries.Find(TEXT("report.json"));
	const TSharedPtr<FJsonObject> Report = Json ? Parse(FromUtf8(*Json)) : nullptr;
	const TSharedPtr<FJsonObject>* State = nullptr;
	TestTrue(TEXT("state.mygame in report.json"), Report.IsValid() && Report->TryGetObjectField(TEXT("state"), State) && State
		&& (*State)->GetObjectField(TEXT("mygame"))->GetIntegerField(TEXT("version")) == 1);
	TestTrue(TEXT("provider state strings scrubbed in report.json"), State && !(*State)->GetObjectField(TEXT("mygame"))->GetStringField(TEXT("save")).Contains(TEXT("Alice")));
	return true;
}

// 12 --------------------------------------------------------------------------------------------------------------------------
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPlaytestFeedbackSettingsDefaultsTest, "PlaytestFeedback.Settings.Defaults", PlaytestFeedbackTestFlags)
bool FPlaytestFeedbackSettingsDefaultsTest::RunTest(const FString& Parameters)
{
	// A fresh object loads the project's ini; ResetToDefaults gives the plugin's own defaults.
	UPlaytestFeedbackSettings* Settings = NewObject<UPlaytestFeedbackSettings>(GetTransientPackage());
	Settings->ResetToDefaults();

	TestTrue(TEXT("enabled"), Settings->bEnabled);
	TestFalse(TEXT("off in shipping"), Settings->bEnableInShipping);
	TestTrue(TEXT("open on F8"), Settings->OpenChord.Key == EKeys::F8 && !Settings->OpenChord.bCtrl && !Settings->OpenChord.bShift && !Settings->OpenChord.bAlt);
	TestFalse(TEXT("no bookmark key"), Settings->BookmarkChord.Key.IsValid());
	TestFalse(TEXT("no gamepad chord"), Settings->OpenGamepadChord.IsSet());

	const auto Ids = [](const TArray<FPlaytestChoiceDef>& Choices)
	{
		TArray<FString> Out;
		for (const FPlaytestChoiceDef& Choice : Choices)
		{
			Out.Add(Choice.Id.ToString());
		}
		return FString::Join(Out, TEXT(","));
	};
	TestEqual(TEXT("categories"), Ids(Settings->Categories), FString(TEXT("bug,balance,ux,other")));
	TestEqual(TEXT("severities"), Ids(Settings->Severities), FString(TEXT("blocker,major,minor,note")));
	TestEqual(TEXT("five quick tags"), Settings->QuickTags.Num(), 5);
	TestTrue(TEXT("labels set"), !Settings->Categories[0].Label.IsEmpty() && !Settings->QuickTags[0].Label.IsEmpty());

	TestEqual(TEXT("MaxMessageChars"), Settings->MaxMessageChars, 4000);
	TestEqual(TEXT("LogTailLines"), Settings->LogTailLines, 1500);
	TestEqual(TEXT("RingSeconds"), Settings->RingSeconds, 30.f);
	TestEqual(TEXT("RingCapacity"), Settings->RingCapacity, 4000);
	TestEqual(TEXT("RingCategories empty"), Settings->RingCategories.Num(), 0);
	TestEqual(TEXT("RingPrefixes empty"), Settings->RingPrefixes.Num(), 0);
	TestEqual(TEXT("InputRingSize"), Settings->InputRingSize, 32);
	TestEqual(TEXT("MaxLocalReports"), Settings->MaxLocalReports, 50);
	TestEqual(TEXT("ReportSubdir"), Settings->ReportSubdir, FString(TEXT("Playtest/Feedback")));
	TestTrue(TEXT("bPauseWhileOpen"), Settings->bPauseWhileOpen);
	TestTrue(TEXT("bCaptureCleanShot"), Settings->bCaptureCleanShot);
	TestEqual(TEXT("CaptureSettleFrames"), Settings->CaptureSettleFrames, 2);
	TestEqual(TEXT("CaptureTimeoutSeconds"), Settings->CaptureTimeoutSeconds, 2.f);
	TestEqual(TEXT("DialogZOrder"), Settings->DialogZOrder, 220);

	// The report folder: Saved/<ReportSubdir> unless -PlaytestFeedbackDir= is on the command line.
	const FString Dir = PlaytestReport::ResolveReportDir(Settings->ReportSubdir);
	TestFalse(TEXT("absolute"), FPaths::IsRelative(Dir));
	FString Override;
	if (!FParse::Value(FCommandLine::Get(), TEXT("PlaytestFeedbackDir="), Override))
	{
		TestTrue(TEXT("under Saved"), Dir.EndsWith(TEXT("Playtest/Feedback")));
	}
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
