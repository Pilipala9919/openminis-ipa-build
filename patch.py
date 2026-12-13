#!/usr/bin/env python3
"""Patch OpenMinis (pinned upstream) into a co-installable 'Minis+' build.

Changes (minimal):
1. Codex client version 0.159.0 -> 0.177.3 so the ChatGPT-subscription
   (Codex OAuth) catalogue lists GPT-6.2 / GPT-6.3 models
   (6.2 needs >= 0.169.0, 6.3 Astra needs >= 0.177.1).
2. Built-in model entries for gpt-6.3-astra / gpt-6.2-astra / gpt-6.2-sol
   + thinking-level ceilings.
3. Bundle id com.openminis.app -> com.pilipala9919.openminis (and matching
   App Group / iCloud container / FileProvider domain / BGTask ids) so the
   sideloaded build coexists with the App Store original instead of
   colliding with it. Display name Minis+, version 1.16.1.
Kept unchanged on purpose: minis:// internal scheme, keychain service
names, .minisbak UTType (backup-file compatibility), test targets.
"""
import pathlib
import sys

ROOT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".")
OLD_ID = "com.openminis.app"
NEW_ID = "com.pilipala9919.openminis"


def sub(path, old, new, count=1, required=True):
    p = ROOT / path
    text = p.read_text()
    n = text.count(old)
    if required and n == 0:
        raise SystemExit(f"PATCH FAILED: {old!r} not found in {path}")
    if count is not None and n != count:
        raise SystemExit(f"PATCH FAILED: {old!r} found {n}x (expected {count}) in {path}")
    p.write_text(text.replace(old, new))
    print(f"patched {path}: {old[:60]!r} x{n}")


def sub_all(path, old, new):
    p = ROOT / path
    text = p.read_text()
    n = text.count(old)
    if n:
        p.write_text(text.replace(old, new))
        print(f"patched {path}: {old!r} x{n}")
    return n


# --- 1. Codex client version -------------------------------------------------
sub("src/ios/Providers/OpenAI/OpenAIProvider.swift",
    'static let codexClientVersion = "0.159.0"',
    'static let codexClientVersion = "0.177.3"')
sub("src/ios/MinisTests/Standalone/CodexModelDiscoveryTests.swift",
    'check("client version is 0.159.0", provider.contains("static let codexClientVersion = \\"0.159.0\\""))',
    'check("client version is 0.177.3", provider.contains("static let codexClientVersion = \\"0.177.3\\""))',
    required=False)

# --- 2. New model entries -----------------------------------------------------
sub("src/ios/Providers/LLMTypes.swift",
    """    static let gpt6Astra = LLMModel(
        id: "gpt-6-astra",""",
    """    /// [Minis+] GPT-6.3 Astra (2026-12-11) / GPT-6.2 Astra+Sol
    /// (2026-11-17), Codex OAuth only. Explicit supportsReasoning and
    /// context/output for the same reasons as gpt61Sol below.
    static let gpt63Astra = LLMModel(
        id: "gpt-6.3-astra",
        displayName: "GPT-6.3 Astra",
        provider: "OpenAI",
        contextWindow: 272_000,
        maxOutputTokens: 128_000,
        supportsReasoning: true
    )

    static let gpt62Astra = LLMModel(
        id: "gpt-6.2-astra",
        displayName: "GPT-6.2 Astra",
        provider: "OpenAI",
        contextWindow: 272_000,
        maxOutputTokens: 128_000,
        supportsReasoning: true
    )

    static let gpt62Sol = LLMModel(
        id: "gpt-6.2-sol",
        displayName: "GPT-6.2 Sol",
        provider: "OpenAI",
        contextWindow: 272_000,
        maxOutputTokens: 128_000,
        supportsReasoning: true
    )

    static let gpt6Astra = LLMModel(
        id: "gpt-6-astra",""")
sub("src/ios/Providers/LLMTypes.swift",
    "        .gpt6Astra, .gpt61Sol, .gpt6Sol, .gpt6Luna,",
    "        .gpt63Astra, .gpt62Astra, .gpt62Sol,\n        .gpt6Astra, .gpt61Sol, .gpt6Sol, .gpt6Luna,")

# --- 3. Thinking-level ceilings ------------------------------------------------
sub("src/ios/Providers/ThinkingLevelCatalog.swift",
    '        ({ $0.hasPrefix("gpt-6-astra") }, .max),',
    """        // [Minis+] GPT-6.3/6.2 Astra + 6.2 Sol: same .max ceiling;
        // dash spellings cover relays that normalise dots to dashes.
        ({ $0.hasPrefix("gpt-6.3-astra") || $0.hasPrefix("gpt-6-3-astra") }, .max),
        ({ $0.hasPrefix("gpt-6.2-astra") || $0.hasPrefix("gpt-6-2-astra") }, .max),
        ({ $0.hasPrefix("gpt-6.2-sol") || $0.hasPrefix("gpt-6-2-sol") }, .max),
        ({ $0.hasPrefix("gpt-6-astra") }, .max),""")

# --- 4. Bundle identity ---------------------------------------------------------
# pbxproj: app + extensions (test targets keep com.openminis.* names)
sub_all("src/ios/Minis.xcodeproj/project.pbxproj",
        f"PRODUCT_BUNDLE_IDENTIFIER = {OLD_ID}", f"PRODUCT_BUNDLE_IDENTIFIER = {NEW_ID}")
sub_all("src/ios/Minis.xcodeproj/project.pbxproj",
        "MARKETING_VERSION = 1.16;", "MARKETING_VERSION = 1.16.1;")

# App Group + iCloud container everywhere under src/ios
for p in sorted((ROOT / "src/ios").rglob("*")):
    if p.is_file() and p.suffix in (".swift", ".entitlements", ".plist") \
            and "MinisTests" not in str(p) and "MinisUITests" not in str(p):
        rel = p.relative_to(ROOT)
        sub_all(str(rel), f"group.{OLD_ID}", f"group.{NEW_ID}")
        sub_all(str(rel), f"iCloud.{OLD_ID}", f"iCloud.{NEW_ID}")

# FileProvider domain, BGTask ids, continued-processing prefix
for p in sorted((ROOT / "src/ios").rglob("*.swift")):
    if "MinisTests" in str(p):
        continue
    rel = str(p.relative_to(ROOT))
    sub_all(rel, f'"{OLD_ID}.files"', f'"{NEW_ID}.files"')
    sub_all(rel, f'"{OLD_ID}.continued."', f'"{NEW_ID}.continued."')

# Info.plist: BGTask ids + Claude OAuth callback scheme (keep .minisbak UTType)
sub_all("src/ios/Info.plist", f"{OLD_ID}.liveactivity-refresh", f"{NEW_ID}.liveactivity-refresh")
sub_all("src/ios/Info.plist", f"{OLD_ID}.continued.*", f"{NEW_ID}.continued.*")
sub("src/ios/Info.plist",
    f"\t\t\t<string>{OLD_ID}</string>",
    f"\t\t\t<string>{NEW_ID}</string>")

# Display name Minis+ (insert after CFBundleName if present, else after <dict>)
info = ROOT / "src/ios/Info.plist"
text = info.read_text()
if "CFBundleDisplayName" not in text:
    marker = "\t<key>CFBundleName</key>"
    if marker in text:
        # insert after the CFBundleName value line
        idx = text.index(marker)
        line_end = text.index("\n", text.index("\n", idx) + 1) + 1
        text = text[:line_end] + "\t<key>CFBundleDisplayName</key>\n\t<string>Minis+</string>\n" + text[line_end:]
    else:
        text = text.replace("<dict>\n", "<dict>\n\t<key>CFBundleDisplayName</key>\n\t<string>Minis+</string>\n", 1)
    info.write_text(text)
    print("patched src/ios/Info.plist: CFBundleDisplayName=Minis+")

# --- 5. App Group fallback for signers without App Groups --------------------
# 全能签-style bought-certificate profiles usually grant no App Group, so
# containerURL(forSecurityApplicationGroupIdentifier:) returns nil and the
# app force-unwraps it at launch (minisAppGroupRoot / migration) -> instant
# crash. Fall back to a sandbox directory (same idea as the macOS branch)
# so the main app launches; extensions simply won't share data.
sub("src/ios/Shared/Platform/AppDirectories.swift",
    """        #if os(iOS)
        FileManager.default.containerURL(forSecurityApplicationGroupIdentifier: groupID)""",
    """        #if os(iOS)
        if let container = FileManager.default.containerURL(forSecurityApplicationGroupIdentifier: groupID) {
            return container
        }
        // [Minis+] Signer profile grants no App Group: fall back to the
        // app sandbox instead of crashing on a nil container.
        let fallback = URL(fileURLWithPath: MinisHomeDirectory(), isDirectory: true)
            .appendingPathComponent("Library/AppGroupFallback", isDirectory: true)
        try? FileManager.default.createDirectory(at: fallback, withIntermediateDirectories: true)
        return fallback""")
sub("src/ios/MinisApp.swift",
    '        let container = fm.containerURL(forSecurityApplicationGroupIdentifier: "group.com.pilipala9919.openminis")!',
    '        guard let container = fm.containerURL(forSecurityApplicationGroupIdentifier: "group.com.pilipala9919.openminis") else { return }')

# --- 6. Hard-disable iCloud sync (no CloudKit entitlement when sideloaded) ---
# Sideload profiles grant no iCloud container; enabling sync touches
# CKContainer and crashes, and the persisted toggle then crash-loops every
# launch. Make both engines refuse to start regardless of the toggle.
sub("src/ios/Agent/Sync/CloudSyncEngine.swift",
    """    func start() async {
        guard isEnabled else {""",
    """    func start() async {
        // [Minis+] iCloud sync hard-disabled in sideload builds.
        syncStatus = .disabled
        return
        guard isEnabled else {""")
sub("src/ios/Agent/Sync/V2/SyncV2Bootstrap.swift",
    """    static var isEnabled: Bool {
        let key = "cloudSync.v2.enabled\"""",
    """    static var isEnabled: Bool {
        // [Minis+] iCloud sync hard-disabled in sideload builds.
        return false
        let key = "cloudSync.v2.enabled\"""")

print("ALL PATCHES OK")
