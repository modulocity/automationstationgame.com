---
title: "Press Kit"
permalink: /presskit.html
author: Automation Station
author_profile: true
classes: press-kit
toc: true
toc_sticky: true
sidebar:
  - title: Factsheet
    download: /assets/downloads/automation-station-images.zip
    download_label: Download Images
    text: |
      **Developer**<br>
      Scott Daley<br>BoxBot Games<br>
      Seattle, Washington

      **Game state**<br>
      Alpha

      **Planned Early Access**<br>
      2028

      **Platform**<br>
      [Windows on Steam](https://store.steampowered.com/app/1991250/Automation_Station/)

      **Players**<br>
      Single-player

      **Genres**<br>
      Automation, crafting, resource management, cozy

      **Engine**<br>
      Unity
studio_logos: [white, dark_blue, black]
screenshots:
  - B0XB0T and the factory
  - Planning a conveyor route
  - Mining ore with a laser
  - Expanding the island with a Geoformer
  - Assembling stators from stacked items
  - A compact island factory
  - Furnaces at night
  - A sprawling production line
  - Unlocking the stacker in the tech tree
  - Conveyor ramps and shaft power
  - Hand-cranked copper presses
artwork:
  - name: Small island factory with the Automation Station logo
    file: thumbnail_1_with_logo
  - name: Small island factory without the logo
    file: thumbnail_1_no_logo
  - name: Expanded island factory with the Automation Station logo
    file: thumbnail_2_with_logo
  - name: Expanded island factory without the logo
    file: thumbnail_2_no_logo
  - name: Main capsule
    file: main_capsule
  - name: Store page background
    file: page_background
  - name: Header capsule
    file: header_capsule
    style: banner
  - name: Small capsule
    file: small_capsule
    preview: /assets/images/art/small_capsule.png
    style: banner
  - name: Vertical capsule
    file: vertical_capsule
    style: portrait
  - name: Library capsule
    file: library_capsule
    style: portrait
  - name: Library hero
    file: library_hero
    preview: /assets/game/island.webp
    style: wide-art
---

## Pitch

*Automation Station* is a cozy, single-player factory builder where you solve crafting puzzles by piecing together modular machines. Automate production, expand your island, discover new biomes, and unlock more advanced machinery.

## Description

Players take control of B0XB0T, a capable little robot whose powerful mining laser can both break rocks and heat a furnace. At first, B0XB0T feeds the furnace one piece of ore at a time. With a coal burner to keep it hot and mechanical arms to load and unload it, B0XB0T can head off to mine more ore. Then it’s time to automate the mining.

As the factory grows, each new machine changes what players can make. The challenge is finding room for it all on an uneven island. Players can reroute belts, move an entire production line, or put the factory to work making more land.

## Gameplay trailer

{% include video id=site.first_trailer_id provider="youtube" %}

[Watch on YouTube](https://youtu.be/{{ site.first_trailer_id }}) · [Download the 1080p MP4](https://drive.google.com/file/d/1PtAKB3fXwNvEJw36p1hHNWUsZe2GgZig/view?usp=drive_link) · [Thumbnails and artwork](https://drive.google.com/drive/folders/1aCsquNIL0nvKgKLy4o4M0gSovEG6hSMa?usp=sharing)

## Features

- **Mix and match machines.** Feed extruded iron into a coiler to make springs. Swap in a cutter to make rods. The materials and the connections determine what comes out.
- **Stack items on a moving belt.** A single conveyor can carry several ingredients into an assembler. The order matters. To make a stator, stack copper wire on top of an iron ingot.
- **Build across uneven terrain.** Route conveyors up slopes and fit heat sources, spinning shafts, and power cables around the island’s hex grid. Pick up and rotate a whole production line when space gets tight.
- **Build a moving factory.** Use pistons to slide machines back and forth and rotators to swing whole sections of the factory into place. Time a moving belt to line up with another just long enough to pass an item across.
- **See the factory at work.** The chunky, toy-like machines show what’s inside them. Follow individual items along a belt and watch furnaces glow as they heat up.
- **Expand the island.** Supply a Geoformer with manufactured items to create space for new production lines. New biomes with their own resources and crafting challenges are planned for Early Access.
- **Set your own pace.** With no combat or time pressure, players can fine-tune a layout, embrace the belt spaghetti, or build a contraption just to watch it run.

## History

I’m Scott Daley, the solo developer behind *Automation Station*. I’ve been making small games and prototypes for about 15 years. In the spring of 2020, I started tinkering with a little conveyor belt prototype and couldn’t put it down.

That summer, I left my job as a software engineer at Google to make games full time. The prototype grew into *Automation Station*, which has been my main project ever since.

<div class="press-heading">
  <h2 id="screenshots">Screenshots</h2>
  {% include press-download.html url="/assets/downloads/automation-station-screenshots.zip" label="all screenshots (ZIP)" text="Download All" %}
</div>

<div class="press-gallery">
{% for scene in page.screenshots %}
  {% assign file = '/assets/images/screenshots/screenshot_' | append: forloop.index | append: '.png' %}
  {% assign preview = '/assets/images/press/screenshot_' | append: forloop.index | append: '.webp' %}
  {% include press-image.html file=file preview=preview name=scene %}
{% endfor %}
</div>

<div class="press-heading">
  <h2 id="artwork">Artwork</h2>
  {% include press-download.html url="/assets/downloads/automation-station-artwork.zip" label="all artwork (ZIP)" text="Download All" %}
</div>

<div class="press-gallery">
{% for art in page.artwork %}
  {% assign file = '/assets/images/art/' | append: art.file | append: '.png' %}
  {% assign preview = '/assets/images/press/' | append: art.file | append: '.webp' %}
  {% assign preview = art.preview | default: preview %}
  {% include press-image.html file=file preview=preview name=art.name style=art.style %}
{% endfor %}
</div>

<div class="press-heading">
  <h2 id="logo">Logo</h2>
  {% include press-download.html url="/assets/downloads/automation-station-logos.zip" label="all logos (ZIP)" text="Download All" %}
</div>

<div class="press-gallery press-logos">
  <div>
    {% include press-image.html file=site.logo name="Full logo with padding" %}
    3200 × 1920
  </div>
  <div>
    {% include press-image.html file="/assets/images/art/library_logo.png" name="Library logo with tight crop" %}
    1280 × 400
  </div>
</div>

<div class="press-gallery press-logos studio-logos">
{% for logo in page.studio_logos %}
  {% assign file = '/assets/images/art/boxbot_' | append: logo | append: '.png' %}
  {% assign name = logo | replace: '_', ' ' | prepend: 'BoxBot Games logo in ' %}
  <div>
    {% include press-image.html file=file name=name style=logo %}
    400 × 550
  </div>
{% endfor %}
</div>

## Monetization Permission

I, Scott Daley, allow and encourage players to create, share, and monetize their gameplay videos from Automation Station on social platforms including, but not limited to, YouTube, Twitch, X, Instagram, and Reddit.

## Contact

[automation.station.game@gmail.com](mailto:automation.station.game@gmail.com)
