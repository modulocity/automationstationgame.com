---
title: "Press Kit"
permalink: /presskit.html
author: Automation Station
author_profile: true
classes: wide
sidebar:
  - title: Factsheet
    text: |
      **Developer**<br>
      Scott Daley<br>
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
      Automation, crafting, resource management

      **Engine**<br>
      Unity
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

<nav class="press-links" aria-label="Press kit">
  <a href="#features">Features</a>
  <a href="#screenshots">Screenshots</a>
  <a href="#artwork">Artwork</a>
  <a href="#logo">Logo</a>
  <a href="#contact">Contact</a>
</nav>

## Description

*Automation Station* is a cozy, single-player factory-building game by Scott Daley. On a tiny island, players piece together modular machines to solve crafting puzzles and use what they make to expand the island.

Players take control of B0XB0T, a little robot whose mining laser can both break rocks and heat a furnace. At first, B0XB0T feeds the furnace one piece of ore at a time. With a coal burner to keep it hot and mechanical arms to load and unload it, B0XB0T can head off to mine more ore. Then it’s time to automate the mining.

As the factory grows, each new machine changes what players can make. The challenge is finding room for it all on an uneven island. Players can reroute belts, move an entire production line, or put the factory to work making more land.

## Features

- **Design a recipe with machines.** Feed extruded iron into a coiler to make springs. Swap in a cutter to make rods. The materials and the connections determine what comes out.
- **Stack items on a moving belt.** A single conveyor can carry several ingredients into an assembler. The order matters. To make a stator, stack copper wire on top of an iron ingot.
- **Build across uneven terrain.** Route conveyors up slopes and fit heat sources, spinning shafts, and power cables around the island’s hex grid. Pick up and rotate a whole production line when space gets tight.
- **See the factory at work.** The chunky, toy-like machines show what’s inside them. Follow individual items along a belt and watch furnaces glow as they heat up.
- **Expand the island.** Supply a Geoformer with manufactured items to create space for new production lines. New biomes with their own resources and crafting challenges are planned for Early Access.
- **Set your own pace.** With no combat or time pressure, players can fine-tune a layout, embrace the belt spaghetti, or build a contraption just to watch it run.

## History

Scott Daley started *Automation Station* as a side project in the spring of 2020. He spent weeks with a friend working out how items move and pile up on a network of conveyor belts. In the summer of 2020, he left his software engineering job to work on the game full time. Those first conveyor belts still sit at the heart of the factory.

## Screenshots

Select an image to preview it or its caption to download the original PNG.

<div class="press-gallery">
{% for scene in page.screenshots %}
  {% assign file = '/assets/images/screenshots/screenshot_' | append: forloop.index | append: '.png' | relative_url %}
  <div>
    <a href="{{ file }}"><img src="{{ '/assets/images/press/screenshot_' | relative_url }}{{ forloop.index }}.webp" alt="{{ scene }}" loading="lazy"></a>
    <a href="{{ file }}" download>{{ scene }} ↓</a>
  </div>
{% endfor %}
</div>

## Artwork

<div class="press-gallery">
{% for art in page.artwork %}
  {% assign file = '/assets/images/art/' | append: art.file | append: '.png' | relative_url %}
  {% assign preview = '/assets/images/press/' | append: art.file | append: '.webp' %}
  <div class="{{ art.style }}">
    <a href="{{ file }}"><img src="{{ art.preview | default: preview | relative_url }}" alt="{{ art.name }}" loading="lazy"></a>
    <a href="{{ file }}" download>{{ art.name }} ↓</a>
    {% if art.file == 'header_capsule' %}
      · <a href="{{ '/assets/images/art/library_header.png' | relative_url }}" download>Library header ↓</a>
    {% endif %}
  </div>
{% endfor %}
</div>

## Logo

<a href="{{ site.logo | relative_url }}"><img src="{{ '/assets/images/art/library_logo.png' | relative_url }}" alt="Automation Station" loading="lazy"></a>

<nav class="press-links" aria-label="Download transparent logos">
  <a href="{{ site.logo | relative_url }}" download>Full logo (PNG) ↓</a>
  <a href="{{ '/assets/images/art/library_logo.png' | relative_url }}" download>Library logo (PNG) ↓</a>
</nav>

## Monetization Permission

I, Scott Daley, allow and encourage players to create, share, and monetize their gameplay videos from Automation Station on social platforms including, but not limited to, YouTube, Twitch, Twitter, Instagram, and Reddit.

## Contact

[automation.station.game@gmail.com](mailto:automation.station.game@gmail.com)
