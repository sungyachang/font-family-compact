// Host-only adapter, linked with the experiment's IntraFamilyBench dependencies.
#include <filesystem>
#include <fstream>
#include <iostream>
#include <set>
#include <stdexcept>
#include "Epub/BackupFont.h"
#include "GfxRenderer.h"
#include "SimNorFlash.h"
#include "TtfFamily.h"
#include "TtfFont.h"
#include "Utf8.h"

struct Stream {
  std::ifstream input;
  bool seekSet(uint32_t offset) { return bool(input.seekg(offset)); }
  int read(void* dst, uint32_t n) {
    input.read(static_cast<char*>(dst), n);
    return input.gcount();
  }
};

void check(bool valid, const char* message) {
  if (!valid) throw std::runtime_error(message);
}

void trace(TtfFont& font, const std::string& text) {
  using Style = EpdFontFamily::Style;
  for (int pt : {10, 12, 16, 18}) {
    check(font.setBodySize(pt), "size");
    GfxRenderer gfx{EpdFontFamily(font.font(0), font.font(1), font.font(2), font.font(3))};
    BackupFont helper(gfx, 1, nullptr, 2, {});
    for (int s = 0; s < 4; ++s) {
      const auto style = Style(s);
      const char* rest = "fi";
      std::cout << "shape " << pt << ' ' << s << ' ' << gfx.hasNativeItalic(1, style)
                << ' ' << int(gfx.family.getKerning('A', 'V', style))
                << ' ' << gfx.family.applyLigatures('f', rest, style) << '\n';
      auto runs = helper.runsOf(text, style, 0);
      auto start = reinterpret_cast<const unsigned char*>(text.data());
      auto p = start;
      size_t index = 0;
      while (*p) {
        while (index + 1 < runs.size() && runs[index + 1].at <= size_t(p - start)) ++index;
        auto effective = runs.empty() ? style : runs[index].style;
        auto cp = utf8NextCodepoint(&p);
        int slot = 0;
        while (slot < 4 && (!font.font(slot) || font.font(slot)->data != gfx.family.getData(effective))) ++slot;
        check(slot < 4, "unresolved slot");
        if ((!runs.empty() && runs[index].backup) || !gfx.family.hasGlyph(cp, effective)) {
          slot = -1;
        }
        std::cout << "glyph " << pt << ' ' << s << ' ' << cp << ' ' << slot;
        if (slot >= 0) {
          auto g = font.glyph(slot, cp);
          check(g, "rasterization");
          const uint8_t* bits = nullptr;
          if (!font.ownsBitmap(g, bits)) bits = font.font(slot)->data->bitmap + g->dataOffset;
          std::cout << ' ' << g->advanceX << ' ' << int(font.font(slot)->data->advanceY)
                    << ' ' << glyphstore::fnv1a(bits, g->dataLength);
        }
        std::cout << '\n';
      }
    }
  }
}

int main(int argc, char** argv) try {
  if (argc != 7) return 2;  // budget, sample, R B I BI (dash for missing)
  uint32_t budget = std::stoul(argv[1]);
  Stream streams[4];
  TtfFontSet::Files sources[1]{};
  ttf::FileProbe probes[4]{};
  uint32_t flash[4]{}, sd[4]{};
  int roles[4]{}, count = 0;
  for (int s = 0; s < 4; ++s) {
    std::filesystem::path path(argv[3+s]);
    if (path == "-") continue;
    streams[s].input.open(path, std::ios::binary);
    sources[0][s] = ttf::fileSource(streams[s], std::filesystem::file_size(path));
    auto& probe = probes[count];
    probe = ttf::probeFile(sources[0][s]);
    check(probe.style >= 0 && !probe.variable && probe.sdBytes != ttf::kSdBytesUnknown, "unsupported file");
    probe.style |= ttf::fileNameStyle(path.filename().c_str());
    roles[count] = s;
    flash[count] = probe.flashBytes;
    sd[count++] = probe.sdBytes;
    std::cout << "sd " << s << ' ' << probe.sdBytes << '\n';
  }
  int chosen[4];
  check(ttf::assignStyles(probes, count, chosen), "style assignment");
  for (int i = 0; i < count; ++i) check(chosen[roles[i]] == i, "wrong style");
  auto fits = [&](uint32_t p) { return ttf::fitsStore(flash, sd, count, budget, p); };
  uint32_t minimum = 1;
  while (minimum <= 64 && !fits(minimum)) ++minimum;
  std::cout << "minimum " << (minimum > 64 ? 0 : minimum) << '\n';
  std::set<uint32_t> tests{32, 54};
  if (minimum <= 64) tests.insert({minimum-1, minimum, minimum+1});
  for (auto pages : tests) {
    glyphstore::PlanInput plan{};
    plan.styleCount = count;
    plan.usableBytes = budget;
    plan.freeMapPages = pages;
    glyphstore::Layout layout{};
    bool ok = false;
    for (auto mode : {glyphstore::kModeFlash, glyphstore::kModeSd}) {
      for (int i = 0; i < count; ++i) {
        plan.styleMode[i] = mode;
        plan.styleBytes[i] = mode == glyphstore::kModeFlash ? flash[i] : (sd[i] == UINT32_MAX ? 0 : sd[i]);
      }
      if ((ok = glyphstore::planLayout(plan, layout))) break;
    }
    SimNorFlash memory(budget, pages);
    TtfFontSet set(memory);
    const uint8_t identity[glyphstore::kIdentityBytes] = {1};
    bool loaded = set.load(sources, 1, identity);
    std::cout << "load " << pages << ' ' << loaded << ' ' << (ok ? layout.geometry.logSize : 0) << '\n';
    check(loaded == fits(pages) && loaded == ok, "loader disagrees with planner");
    if (loaded && pages == 54) trace(*set.font(0), argv[2]);
  }
} catch (const std::exception& e) {
  std::cerr << e.what() << '\n';
  return 1;
}
