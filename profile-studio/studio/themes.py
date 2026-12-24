"""The other colour themes. Each one changes the hue of the colours in palette.py and keeps how light or dark they are,
so everything that is easy to read stays easy to read. check.py measures the contrast in all of them.

name: (changes for the night, changes for the day)
"""

THEMES = {
    "lagoon": ({}, {}),         # the colours in palette.py: teal and amber
    "midnight": (  # dark blue and sky blue
        dict(
            card="#161d30", line="#374363", ink="#f0f4fd", soft="#acb8d6", accent="#85cfff", on_accent="#08161f",
            chip="#252e48", tile="#252e48", base="#6f778b", model="#2cacf0", m0="#385b71", m1="#2273a0", m2="#2cacf0",
            m3="#aaddff", on_m0="#f0f9fe", on_m1="#f0f9fe", on_m2="#08161f", on_m3="#08161f", wall="#1f2a48",
            stripe="#1a243f", skirt="#12192d", rug1="#3b4d80", rug2="#4d64a3", rug3="#67bbf0", bezel="#0e121d",
            bezel_hi="#525e7c", screen="#111625", stand="#333c53", steam="#8995b4", r0="#385b71", r1="#2273a0", r2="#2cacf0",
            r3="#aaddff", flash="#eaf6ff", t_ink="#e2e7f4", t_docs="#acb8d6",
        ),
        dict(
            card="#f6f8fe", line="#cad4ed", ink="#1b243d", soft="#525e7c", accent="#2564b3", chip="#e3eafb", tile="#e0e8fa",
            base="#9ca3b4", model="#2669be", m0="#85b2ef", m1="#5891dd", m2="#2c66b1", m3="#133d70", on_m0="#0d1928",
            on_m1="#0c1521", wall="#d5e0fa", stripe="#cbd7f5", skirt="#b3c2e7", rug1="#627bc1", rug2="#7a95e1",
            rug3="#a7ccfe", bezel="#232b3f", bezel_hi="#677493", screen="#111625", stand="#58637d", r0="#385b71",
            r1="#2273a0", r2="#2cacf0", r3="#aaddff", flash="#eaf6ff", t_ink="#e2e7f4", t_docs="#acb8d6",
        ),
    ),
    "forest": (  # green and gold
        dict(
            card="#122218", line="#304b3a", ink="#eff6f1", soft="#a8bfaf", accent="#e5c34b", on_accent="#191405",
            chip="#1f3527", tile="#1f3527", base="#60806e", model="#e3b831", m0="#554d30", m1="#856919", m2="#e3b831",
            m3="#f8e99f", on_m0="#fcf7e8", on_m1="#fcf7e8", on_m2="#191405", on_m3="#191405", wall="#183222",
            stripe="#132b1c", skirt="#0d1e14", rug1="#2e5b3f", rug2="#3d7552", rug3="#cbaf51", bezel="#0c150f",
            bezel_hi="#4c6654", screen="#0d1a12", stand="#2e4235", steam="#849d8c", r0="#554d30", r1="#856919", r2="#e3b831",
            r3="#f8e99f", flash="#fcf4dc", t_ink="#e0eae3", t_docs="#a8bfaf",
        ),
        dict(
            card="#f5faf6", line="#c6dacc", ink="#152b1d", soft="#4c6554", accent="#2f7729", chip="#e1eee5", tile="#deece2",
            good="#8a5200", base="#90ab9b", model="#317e2a", m0="#8dbf87", m1="#62a25b", m2="#367830", m3="#1a4916",
            on_m0="#0f1c0e", on_m1="#0d180c", wall="#d2e6d8", stripe="#c6decd", skirt="#adcbb6", rug1="#508e67",
            rug2="#68aa7f", rug3="#a4db9d", bezel="#1f3025", bezel_hi="#627c6a", screen="#0d1a12", stand="#546a5b",
            r0="#554d30", r1="#856919", r2="#e3b831", r3="#f8e99f", flash="#fcf4dc", t_ink="#e0eae3", t_docs="#a8bfaf",
        ),
    ),
    "violet": (  # violet and pink
        dict(
            card="#21192f", line="#4a3c62", ink="#f5f2fd", soft="#bdb1d5", accent="#ffa6cd", on_accent="#1e0f16",
            chip="#342848", tile="#342848", base="#7a7197", model="#e478aa", m0="#6e4a59", m1="#985172", m2="#e478aa",
            m3="#ffc1db", on_m0="#fef4f8", on_m1="#fef4f8", on_m2="#1e0f16", on_m3="#1e0f16", wall="#312347",
            stripe="#2a1d3e", skirt="#1d152c", rug1="#59417f", rug2="#7254a2", rug3="#e893b9", bezel="#140f1c",
            bezel_hi="#64577c", screen="#191324", stand="#403652", steam="#9b8fb4", r0="#6e4a59", r1="#985172", r2="#e478aa",
            r3="#ffc1db", flash="#fef0f5", t_ink="#e9e4f4", t_docs="#bdb1d5",
        ),
        dict(
            card="#f9f7fe", line="#d8ceed", ink="#2a1e3d", soft="#63577c", accent="#a62e72", chip="#ede6fb", tile="#ebe4fa",
            base="#a59ebe", model="#b02f79", m0="#e98fba", m1="#d3639d", m2="#a53673", m3="#681946", on_m0="#26101b",
            on_m1="#200e17", wall="#e4daf9", stripe="#dcd0f5", skirt="#c8bae7", rug1="#8b6ac0", rug2="#a683e1",
            rug3="#ffadd3", bezel="#2f263f", bezel_hi="#796d93", screen="#191324", stand="#685d7d", r0="#6e4a59",
            r1="#985172", r2="#e478aa", r3="#ffc1db", flash="#fef0f5", t_ink="#e9e4f4", t_docs="#bdb1d5",
        ),
    ),
    "graphite": (  # grey and mint
        dict(
            card="#1c1e21", line="#41444a", ink="#f3f4f6", soft="#b6b8be", accent="#62e1b0", on_accent="#081811",
            chip="#2d3034", tile="#2d3034", good="#ffcf73", base="#737881", model="#1abd8a", m0="#37604f", m1="#1a7e5d",
            m2="#1abd8a", m3="#93ebc5", on_m0="#ecfcf4", on_m1="#ecfcf4", on_m2="#081811", on_m3="#081811", wall="#292c31",
            stripe="#23252a", skirt="#181a1e", rug1="#4b505a", rug2="#616773", rug3="#64c8a0", bezel="#111214",
            bezel_hi="#5c5e64", screen="#151719", stand="#3a3c41", steam="#93969c", r0="#37604f", r1="#1a7e5d", r2="#1abd8a",
            r3="#93ebc5", flash="#e2fbef", t_ink="#e6e7e9", t_docs="#b6b8be",
        ),
        dict(
            card="#f8f8fa", line="#d2d4d9", ink="#23252a", soft="#5c5e64", accent="#017851", chip="#e8eaed", tile="#e6e8eb",
            good="#8a5200", base="#9fa3ab", model="#017e55", m0="#80c0a0", m1="#4da37d", m2="#147954", m3="#024930",
            on_m0="#0b1c14", on_m1="#0b1811", wall="#dee0e5", stripe="#d4d7dd", skirt="#bfc2ca", rug1="#787f8c",
            rug2="#9299a7", rug3="#96dbb9", bezel="#2a2c30", bezel_hi="#71747a", screen="#151719", stand="#616368",
            r0="#37604f", r1="#1a7e5d", r2="#1abd8a", r3="#93ebc5", flash="#e2fbef", t_ink="#e6e7e9", t_docs="#b6b8be",
        ),
    ),
    "sunset": (  # wine red and coral
        dict(
            card="#2d161a", line="#5f373e", ink="#fdf0f2", soft="#d4adb3", accent="#ffaf90", on_accent="#1f100a",
            chip="#45242b", tile="#45242b", base="#8d6e76", model="#ee7d4f", m0="#724c3d", m1="#9f5436", m2="#ee7d4f",
            m3="#ffc6b1", on_m0="#fef5f2", on_m1="#fef5f2", on_m2="#1f100a", on_m3="#1f100a", wall="#431e26",
            stripe="#3b1920", skirt="#2a1116", rug1="#783946", rug2="#994a5b", rug3="#f09775", bezel="#1b0e10",
            bezel_hi="#795259", screen="#231014", stand="#503338", steam="#b28a90", r0="#724c3d", r1="#9f5436", r2="#ee7d4f",
            r3="#ffc6b1", flash="#fff1ec", t_ink="#f3e2e5", t_docs="#d4adb3",
        ),
        dict(
            card="#fef6f7", line="#eccacf", ink="#3a1a21", soft="#795259", accent="#ac3824", chip="#fae4e7", tile="#f9e1e4",
            base="#b69ba2", model="#b53a25", m0="#ed9583", m1="#d86b57", m2="#aa3e2b", m3="#6b2013", on_m0="#27110d",
            on_m1="#210f0b", wall="#f8d6db", stripe="#f3cbd1", skirt="#e4b4bb", rug1="#b75f71", rug2="#d7778a",
            rug3="#feb5a5", bezel="#3d2328", bezel_hi="#90686e", screen="#231014", stand="#7b595e", r0="#724c3d",
            r1="#9f5436", r2="#ee7d4f", r3="#ffc6b1", flash="#fff1ec", t_ink="#f3e2e5", t_docs="#d4adb3",
        ),
    ),
}
