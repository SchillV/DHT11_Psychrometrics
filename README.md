# Characterising the DHT11 Sensor Against Theoretical Psychrometric Predictions

English · [Română](README.ro.md)

How well does a sub-$2 DHT11 temperature/humidity sensor follow physics? I tested the accuracy of this DHT11 sensor with an ESP32 board with nothing but a shoebox, the power of the sun and a sprinkle of data science. For $2, this sensor is pretty accurate, although it does have a flaw, which will be covered below.

<details>
<summary><b>Table of contents</b></summary>

- [TL; DR](#tl-dr)
- [Repository contents](#repository-contents)
- [What is the Psychrometric relation?](#what-is-the-psychrometric-relation)
- [The Sensor (DHT11)](#the-sensor-dht11)
- [The Experiment (Methodology and equipment)](#the-experiment-methodology-and-equipment)
  - [The Setup](#the-setup)
  - [The Heat Source](#the-heat-source)
  - [The Program](#the-program)
  - [The Data](#the-data)
  - [The Three Sessions](#the-three-sessions)
  - [The Statistical Analysis](#the-statistical-analysis)
- [The Results](#the-results)
  - [Session 1 (Run 1)](#session-1-run-1)
  - [Session 2 (Run 2): The Main Session](#session-2-run-2-the-main-session)
  - [Session 3 (Run 3): The Board and the Mystery Jumps](#session-3-run-3-the-board-and-the-mystery-jumps)
  - [Comparing the Sessions](#comparing-the-sessions)
- [Limitations](#limitations)
- [Conclusions](#conclusions)
  - [Future Work](#future-work)
- [References](#references)
- [Disclaimers](#disclaimers)

</details>

## TL; DR

- The DHT11 tracks the theoretical trend very well (R² ≈ 0.95 in Sessions 1 and 2), but **reads systematically high**: mean residual +3.38 % RH (Session 1) and +5.80 % RH (Session 2), with Bland–Altman limits of agreement entirely above zero.
- The bias is **proportional** to the temperature rise: the measured slope (−1.49 and −1.99 %/°C) is shallower than the theoretical one (−2.00 and −2.72 %/°C).
- Around **34–35 °C** the sensor makes sudden, identical jumps of ±2.9 °C and ∓2.0 % RH, in all three sessions. This looks like a threshold in the sensor's internal compensation table, not an external disturbance.
- Moving the ESP32 outside the box did not remove the bias or the jumps, so the board's self-heating is not the main cause.
- The sensor is not suitable for verifying operating-room conditions (ANSI/ASHRAE 170, ±5 % RH): its bias and limits of agreement use up essentially the whole tolerance.

## Repository contents

```
├── README.md        <-- this file (English)
├── README.ro.md     <-- Romanian version
├── data/            <-- raw CSV files for the three sessions
├── images/          <-- the images used in this file
├── plots/           <-- the data plots of each experiment, separated by language
└── scripts/         <-- ESP32 sketch and main script used for this experiment
```

## What is the Psychrometric relation?

In very simple terms, the Psychrometric relation describes the relationship between _humidity_ and _temperature_.

Air always carries some water vapour, but there is a limit to how much it can hold, and that limit depends heavily on the temperature: warm air can hold far more vapour than cold air. The limit is called the *saturation vapour pressure*, $e_{sat}(T)$, and it grows exponentially with temperature (that's the Clausius–Clapeyron relation, derived properly in [[3](#ref-3)]). What a humidity sensor reports is the *relative* humidity (RH): how much vapour is actually in the air ($e$), as a percentage of that limit:

$$
\mathrm{RH} = 100 \cdot \frac{e}{e_{sat}(T)} \quad [\mathrm{Percent}]
$$

Now picture a sealed box. No moisture gets in or out, so $e$ stays the same, but when the box heats up the limit $e_{sat}(T)$ shoots up. The air holds exactly as much water as before, but it could hold a lot more, so it ends up "emptier". There is no simple exact formula for $e_{sat}(T)$, so in practice it is calculated with empirical approximations. Buck's equations [[2](#ref-2)], the Magnus formula in the improved form of Alduchov and Eskridge [[1](#ref-1)] and the Tetens equation used below are popular ones, and all of them stay within about 0.3 % of the exact value between 0 and 50 °C.

In other words, as the temperature increases, the measured relative humidity should go down.

The theoretical baseline assumes conservation of absolute humidity in the sealed chamber. The saturation vapour pressure of water at temperature *T* (°C) is computed with the Tetens equation [[12](#ref-12)], in the form given by Murray [[11](#ref-11)] (rewritten here for T in °C):

$$
e_{sat}(T) = 6.1078 \cdot \exp\left(\frac{17.27\,T}{T + 237.3}\right) \quad [\mathrm{hPa}]
$$

Given that the partial pressure of water vapour stays constant relative to the reference state (*T*<sub>ref</sub>, RH<sub>ref</sub>), the theoretical relative humidity at temperature *T* is:

$$
\mathrm{RH}_{theor}(T) = \frac{\mathrm{RH}_{ref}}{100} \cdot \frac{e_{sat}(T_{ref})}{e_{sat}(T)} \cdot 100
$$

The reference point (*T*<sub>ref</sub>, RH<sub>ref</sub>) is the median of the first 5 readings of each session. Residuals are defined as: **residual = RH<sub>measured</sub> − RH<sub>theoretical</sub>**.


## The Sensor (DHT11)

The main star of the show is the DHT11 sensor. It's a low cost temperature and humidity sensor made by ASAIR. Because of its low cost (around $2), it's very common in enthusiast and didactic applications, from IoT, to smart house projects to mechatronics. It's the smallest and cheapest from ASAIR's lineup (compared to the bigger and bolder DHT22).

In essence, this sensor features two components: a capacitive humidity sensor and what's known as a thermistor (essentially a resistor that changes its electrical resistance with its temperature).

[Adafruit's website](https://learn.adafruit.com/dht/overview) mentions the DHT11 as being "good for 20-80% humidity with 5% accuracy"

The sensor features 4 pins:
- VCC (3.3V or 5V)
- DATA (single wire data output)
- NC (Do not connect)
- GND (ground)

In order to get a proper reading from this sensor by the board, it needs to be connected to a resistor, so as to not short it (don't ask how I know this). Occasionally, DHT11 sensors can be found on a breakout board, which streamlines the setup. This features only 3 pins (omitting the NC pin) and an integrated resistor (no need to connect it to an external one), just plug and play! This setup is what was used in the experiment.

## The Experiment (Methodology and equipment)

Conceptually, this experiment is very simple: find a way to gradually bring up the temperature of the sensor in a closed environment, record the temperature and humidity, calculate the relationship between the two, and check if it matches what we'd expect. Two main challenges arise from this setup: first, to find a closed environment, and second, to find a steady source of heat, which can be applied relatively even to said environment. Luckily, we have a pretty reliable source of heat which (some of us) see every day: the sun! Thus, the solution was for me to seal the sensor in a small box, leave it out in the sun for a few minutes, and see what happens. Easy enough, right?

### The Setup

The sensor was held in two boxes: a smaller plastic box, in order to act as the sealed environment, which was then placed in a black cardboard box, in order to maximise the amount of heating received by the sun. It's not an ideal setup, to be fair, but it's the best setup with what I had available at the moment.

<p align="center">
  <img src="images/fig0_setup_en.png" alt="Experimental Setup">
  <i>Figure 0. The experimental setup.</i>
</p>


### The Heat Source

Why the sun? Partly because it's free, but also because it turns out to be a surprisingly good heater for this experiment: it adds no moisture to the box (a heat source that did would ruin the whole premise), it warms things up gradually, and under a clear sky it's reasonably reproducible. The black cardboard box does two jobs: it soaks up the sunlight, and it keeps the wind off the plastic box.

The other half of the deal is the sealing, because the whole theory rests on the amount of water vapour in the box staying constant. The holes where the cables pass through were plugged with paper tissues, which keeps that assumption more or less true, and the sensor was held up on a small support so that it hangs in the middle of the box without touching the walls.

If the weather isn't on your side and you want to repeat this, any "dry" heat source should do the job, like a hair dryer or a radiator, as long as the heat doesn't damage the electronics.

### The Program

In order to record everything, I used the ESP32 development board. It's a lightweight board that has everything needed for this experiment. What's especially great is that it has an integrated bluetooth and wireless receiver onboard, as well as integrated flash memory, which means less cables and sd cards to manage (compared to an arduino or raspberry pi). I used the `WiFi.h` library in order to make a web interface. Accessing the data is as easy as connecting to the ESP32's ip address with your trusty web browser and click a button. A csv with all recordings since the board was turned on and cached will then be downloaded.

### The Data

The board reads the sensor every 2 seconds (the fastest the DHT11's communication protocol allows) and keeps every reading in its RAM. The page it serves on port 80 shows the current temperature and humidity and refreshes itself every 5 seconds, and the `/csv` route returns the whole log as a downloadable file with three columns: `time_s`, `temperature_c` and `humidity_pct`.

<p align="center">
  <img src="images/fig1_web_ui.png" alt="ESP32 web interface">
  <i>Figure 1. The web interface served by the ESP32, reachable from any device on the local WiFi network. It shows the current temperature and humidity, the number of readings, and a direct CSV download link.</i>
</p>

### The Three Sessions

I ran the experiment three times, tweaking the setup after each run. In the descriptions below, "clean data" means the jump-free stretch of a run that I actually analysed.

**Session 1 (Run 1).** The first attempt. The DHT11 and the ESP32 sat together inside the plastic box, which I left partly open so the USB cable could get out. That opening let the air inside mix with the air outside, so this is the least sealed of the three runs. Recording lasted 5.1 clean minutes (153 readings), with the temperature covering 27.7–34.9 °C, until something abrupt happened: the temperature changed by −2.9 °C within a single 2-second sampling interval.

**Session 2 (Run 2).** This time the plastic box (still containing both the sensor and the ESP32) went inside the black cardboard box, with all the openings sealed. The temperature rose gradually from 23.4 °C to 36.6 °C over about 32 minutes. At t ≈ 12.3 min, at about 34.5 °C, the same kind of sudden jump appeared (ΔT = −2.9 °C, ΔRH = +2.0 %). Clean data analysed: 5.5–12.0 min (195 readings), 28–35 °C.

**Session 3 (Run 3).** To rule out the ESP32 warming up the sensor, I moved the board outside the plastic box. Only the DHT11 (with its data cable) stayed inside, and the plastic box went back into the cardboard box. The temperature rose from 24.8 °C to 35.0 °C over about 33 minutes, and the jumps came back: three of them, at about 34.5 °C (t ≈ 17.2, 25.4 and 27.9 min), each with ΔT = ±2.9 °C and ΔRH = ∓2.0 %. Clean data analysed: 2.0–10.0 min (240 readings), 25–32 °C.

<p align="center">
  <img src="images/fig2_run3_setup.png" alt="Session 3 setup">
  <i>Figure 2. Session 3 configuration: the ESP32 sits outside the plastic box to remove the board's thermal influence on the sensor. The plastic box stays inside the black cardboard box.</i>
</p>

### The Statistical Analysis
The analysis includes:

- a linear regression of RH against temperature (slope, intercept, standard errors, R²), with the empirical slope compared against the theoretical slope of the psychrometric model;
- the Pearson correlation coefficient (*r*) with its p-value;
- RMSE of the measurements against the theoretical curve, as a percentage;
- a one-sample t-test on the residuals, with H₀: μ<sub>residual</sub> = 0, to test for systematic bias;
- Bland–Altman analysis [[4](#ref-4), [5](#ref-5)] of agreement between experiment and theory, using the mean bias and the 95 % limits of agreement (mean ± 1.96·SD).


## The Results

The three summary figures below (Figures 3, 4 and 5) share the same layout. At the top, temperature (red) and humidity (blue, dashed) over time. At the bottom left, humidity against temperature: the sensor's readings are the blue dots, the theoretical curve is green, and the sensor's own straight-line fit is the dashed orange line. At the bottom right, a Bland–Altman plot, which shows how far the sensor is from the theory (vertical axis) across the range of humidity values; the shaded band is the 95 % limits of agreement, the zone where 95 % of the differences between sensor and theory fall.

In the tables, the residual is measured minus theoretical humidity, so a positive number means the sensor reads higher than the theory says it should. R² tells you how close the readings are to a straight line (1 would be perfect), and the RMSE is the typical size of the gap to the theory.

### Session 1 (Run 1)

The first run gave me 153 readings between 27.7 and 34.9 °C. The temperature climbed steadily and the relative humidity fell along with it, which is the direction the theory says it should go.

<p align="center">
  <img src="plots/en/exp1/07_summary_panel.png" alt="Session 1 Results">
  <i>Figure 3. Session 1 results: temperature and humidity over time (top), RH vs. temperature with linear regression and theoretical curve (bottom left), Bland–Altman plot (bottom right).</i>
</p>

| Indicator | Session 1 | Theoretical value / threshold |
|---|---|---|
| n readings | 153 | — |
| Empirical slope (%/°C) | −1.486 ± 0.027 | −1.997 |
| R² (linear regression) | 0.9534 | — |
| Pearson r | −0.9764 (p < 0.001) | — |
| RMSE vs. theory (%) | 3.71 | — |
| Mean residual (%) | +3.38 | 0 |
| SD of residuals (%) | 1.52 | — |
| t-test (H₀: μ = 0) | t = 27.55; p < 0.001 | p < 0.05 → H₀ rejected |
| Bland–Altman bias (%) | +3.38 | 0 |
| 95 % limits of agreement (%) | [+0.41; +6.36] | — |

*Table 1. Statistical results for Session 1 (n = 153, T = 27.7–34.9 °C).*

Time to translate those numbers. An R² of 0.9534 means the readings sit very close to a straight line, so the sensor is behaving consistently. The problem is that the line is in the wrong place: on average the DHT11 reads 3.38 % RH higher than the theory predicts, and the t-test says that's no fluke (p < 0.001), so the sensor really doesn't agree with the theory on average. The Bland–Altman limits of agreement, [+0.41; +6.36] %, are entirely positive, which tells the same story: the sensor systematically overestimates the humidity. On top of that, the sensor's slope (−1.486 %/°C) is flatter than the theoretical one (−1.997 %/°C), a difference of +0.511 %/°C. In other words, the bias isn't constant: it grows as the box heats up (a *proportional* bias).

### Session 2 (Run 2): The Main Session

Session 2 is the cleanest dataset of the whole study, and the one I trust the most. This time the box was sealed properly, so the warm-up was slower and smoother, and I got 195 clean readings between 28 and 35 °C.

<p align="center">
  <img src="plots/en/exp2/07_summary_panel.png" alt="Session 2 Results">
  <i>Figure 4. Session 2 results. Temperature rises more slowly and evenly than in Session 1, reflecting the better thermal insulation of the double box. The disturbance at t ≈ 12.3 min shows up as a discontinuous jump.</i>
</p>

| Indicator | Session 2 | Theoretical value / threshold |
|---|---|---|
| n readings | 195 | — |
| Empirical slope (%/°C) | −1.986 ± 0.034 | −2.723 |
| R² (linear regression) | 0.9460 | — |
| Pearson r | −0.9726 (p < 0.001) | — |
| RMSE vs. theory (%) | 6.10 | — |
| Mean residual (%) | +5.80 | 0 |
| SD of residuals (%) | 1.89 | — |
| t-test (H₀: μ = 0) | t = 42.94; p < 0.001 | p < 0.05 → H₀ rejected |
| Bland–Altman bias (%) | +5.80 | 0 |
| 95 % limits of agreement (%) | [+2.10; +9.50] | — |

*Table 2. Statistical results for Session 2 (n = 195, T = 28–35 °C).*

Same story as Session 1, only more pronounced: a very good straight-line fit (R² = 0.946), a mean bias of +5.80 % RH against the theory, and a t-test that rejects "the sensor agrees with the theory" with p < 0.001. One thing worth noting: the limits of agreement, [+2.10; +9.50] %, are *wider* than in Session 1 (7.4 vs. 6.0 percentage points across), and the residuals are more spread out too (SD of 1.89 vs. 1.52 %), even though the warm-up was slower and smoother.

### Session 3 (Run 3): The Board and the Mystery Jumps

This run had two jobs: to check whether the ESP32 was warming up the sensor, and to find out what causes the sudden jumps that showed up around 34.5 °C in every earlier session.

<p align="center">
  <img src="plots/en/exp3/07_summary_panel.png" alt="Session 3 Results">
  <i>Figure 5. Session 3 results. The clean phase (0–8 min after truncation) gives R² = 0.028, explained by the narrow temperature range and the sensor's 1 % resolution. The triple disturbances in the equilibrium phase (t > 10 min) appear as repeated rectangular jumps.</i>
</p>

The warm-up (the clean phase in the figure) has a very poor straight-line fit, for the reasons in the caption. The interesting part comes afterwards, and it's honestly the most important result of this whole experiment. Once the box reached thermal equilibrium and the temperature hovered around 34–35 °C, an automatic detector found three identical sudden jumps:

| Time | ΔT | ΔRH | Cumulative offset applied |
|---|---|---|---|
| t = 17.23 min | −2.9 °C | +2.0 % | +2.90 °C / −2.00 % |
| t = 25.43 min | +2.9 °C | −2.0 % | 0.00 °C / 0.00 % |
| t = 27.93 min | −2.9 °C | +2.0 % | +2.90 °C / −2.00 % |

*Table 3. Calibration jumps detected automatically in the equilibrium phase of Session 3.*

Look at how regular they are: always the same size (±2.9 °C and ±2.0 % RH), both channels jumping at the same moment in opposite directions, and always at about the same temperature (34–35 °C) in all three sessions. That's far too tidy to be an external disturbance, and it points clearly to an **internal calibration artefact of the DHT11**. My best explanation is that the sensor's internal compensation algorithm uses a discrete calibration table with a segment boundary somewhere around 34–35 °C. When the temperature hovers right at that boundary during thermal equilibrium, the sensor flips back and forth between two different correction values, and that produces the rectangular jumps.

To double-check that these really are glitches, I removed them by adding up the offsets (the last column of the table) and applying them to the data. The signal becomes continuous again and agrees much better with the theory:

<p align="center">
  <img src="plots/en/exp3/09_artifact_correction_comparison.png" alt="Artifact Correction">
  <i>Figure 6. Session 3: original vs. corrected data. Correcting with the cumulative offset restores the continuity of the signal and improves agreement with theory (R² goes from 0.028 to 0.662, Pearson r from +0.168 to −0.814).</i>
</p>

As for the ESP32 question, the answer is in the next section.

### Comparing the Sessions

<p align="center">
  <img src="plots/en/exp1/08_cross_run_comparison.png" alt="Cross Run Comparison">
  <i>Figure 7. Comparison across sessions: residuals against the theoretical prediction for the three sessions, with mean-bias lines. Session 1 (blue) has the smallest bias and the smallest variance.</i>
</p>

| Indicator | Session 1 | Session 2 | Session 3 |
|---|---|---|---|
| n readings | 153 | 195 | 240 |
| Empirical slope (%/°C) | −1.486 | −1.986 | +0.108 |
| Theoretical slope (%/°C) | −1.997 | −2.723 | −2.036 |
| R² (regression) | 0.9534 | 0.9460 | 0.0283 |
| RMSE vs. theory (%) | 3.71 | 6.10 | 11.77 |
| Mean residual (%) | +3.38 | +5.80 | +10.64 |
| 95 % limits of agreement (%) | [+0.41; +6.36] | [+2.10; +9.50] | [+0.75; +20.53] |

*Table 4. Statistical comparison across sessions (clean phases).*

Putting the three sessions side by side, the mean residual grows from +3.38 % (Session 1) to +5.80 % (Session 2) to +10.64 % (Session 3). Independent-samples t-tests on every pair of sessions gave p < 0.001, so the sessions really do differ from each other. I think most of that comes from the different starting conditions: the temperature and humidity at the start of each run set the slope of the theoretical curve that everything else is compared against.

Now the ESP32. Sessions 1 and 2 had the board inside the box, and Session 3 didn't. If the board's heat were contaminating the readings, moving it out should have reduced the bias, and it didn't. That suggests the ESP32 overheating did not significantly affect the sensor.

## Limitations

The biggest limitation of this study would be the sample size, naturally. An `n=1` study could just point to a faulty instance of the DHT11 sensor, not the sensor itself.

The boxes in which the testing was performed could also be better sealed, which would make the results more robust. If there was a way for moisture to pass through the environment, it would of course compromise the relationship between it and the temperature of the system.

## Conclusions

So, how well does a sub-$2 sensor follow the physics? Pretty well, with a few caveats. After three sessions (each with a better setup than the one before), this is what I found:

- **It follows the theory's trend, but reads high.** The DHT11 tracks the theoretical curve with an excellent linear correlation in Sessions 1 and 2 (R² ≈ 0.95), but it overestimates the relative humidity: the mean bias goes from +3.38 % RH (Session 1) to +5.80 % RH (Session 2), the Bland–Altman limits of agreement are positive across the whole range, and the t-test rules out chance (p < 0.001) in every session.
- **The bias isn't constant.** The measured slope is flatter than the theoretical one, so the further the temperature rises above the starting point, the further the sensor drifts from the theory.
- **There's a glitch at about 34–35 °C.** The sensor produces simultaneous rectangular jumps in both channels (ΔT = ±2.9 °C, ΔRH = ∓2.0 %), identical in size and alternating in direction, at the same temperature in all three sessions. I attribute it to a threshold in the sensor's internal calibration table.
- **It isn't the ESP32.** Moving the board outside the box (Session 3) neither removed the jumps nor significantly reduced the bias, which points to the sensor's own calibration as the main source of the deviation.

Does any of this matter? That depends on what you want to use it for. Reviews of low-cost air-quality sensors keep finding that their performance depends on the operating conditions and that they need calibrating against a reference [[8](#ref-8)], yet most of the IoT monitoring systems surveyed in [[9](#ref-9)] were deployed without any calibration. The DHT11 is no exception. For a hobby weather station or a smart house project, being off by a few percent is no big deal. But I wouldn't trust it to verify something like operating-room conditions, where standards such as ANSI/ASHRAE 170 define the ranges to maintain (whether small deviations actually harm patients is another matter: a study of 14,519 operations found no significant link to infection rates [[10](#ref-10)]). The biases I measured (+3.38 and +5.80 % RH) are comparable to the ±5 % RH accuracy the sensor promises, and the limits of agreement reach well beyond it.

All of this comes with the caveats above: one sensor, one homemade box, and a theoretical model standing in for a reference instrument.

### Future Work

If I ever come back to this experiment, here's what I'd like to do:

- **Add a reference.** Repeat the experiment next to better sensors such as the DHT22 and the SHT31 (±0.3 °C, ±2 % RH), which could act as an internal reference to quantify the DHT11's absolute error. Others have done related work: Koestoer et al. proposed a simple calibration method for the DHT22's humidity readings in tropical climates [[6](#ref-6)], and Yulizar et al. compared the DHT11, DHT22 and DS18B20 for temperature, in the lab and in a 24-hour field test against weather-station data [[7](#ref-7)].
- **Poke at the glitch.** Study the critical 34–36 °C range in detail with active thermal control (PWM heating, for example) to pin down exactly where that internal threshold sits.
- **Close the loop.** Extend the system into a real closed-loop microclimate controller, with a fan and a heating element.
- **Watch it over time.** Repeat the sessions over several days to measure drift and learn about the sensor's long-term stability.


## References

1. <a id="ref-1" name="ref-1"></a>O. A. Alduchov and R. E. Eskridge, "Improved Magnus form approximation of saturation vapor pressure," *Journal of Applied Meteorology*, vol. 35, no. 4, pp. 601–609, Apr. 1996. doi: [`10.1175/1520-0450(1996)035<0601:IMFAOS>2.0.CO;2`](<https://doi.org/10.1175/1520-0450%281996%29035%3C0601:IMFAOS%3E2.0.CO;2>)
2. <a id="ref-2" name="ref-2"></a>A. L. Buck, "New equations for computing vapor pressure and enhancement factor," *Journal of Applied Meteorology*, vol. 20, no. 12, pp. 1527–1532, Dec. 1981. doi: [`10.1175/1520-0450(1981)020<1527:NEFCVP>2.0.CO;2`](<https://doi.org/10.1175/1520-0450%281981%29020%3C1527:NEFCVP%3E2.0.CO;2>)
3. <a id="ref-3" name="ref-3"></a>C. F. Bohren and B. A. Albrecht, *Atmospheric Thermodynamics*, 2nd ed. Oxford, UK: Oxford University Press, 2023, ISBN 978-0-19-887270-2.
4. <a id="ref-4" name="ref-4"></a>J. M. Bland and D. G. Altman, "Statistical methods for assessing agreement between two methods of clinical measurement," *The Lancet*, vol. 327, no. 8476, pp. 307–310, Feb. 1986. doi: [10.1016/S0140-6736(86)90837-8](https://doi.org/10.1016/S0140-6736(86)90837-8)
5. <a id="ref-5" name="ref-5"></a>D. Giavarina, "Understanding Bland Altman analysis," *Biochemia Medica*, vol. 25, no. 2, pp. 141–151, Jun. 2015. doi: [10.11613/BM.2015.015](https://doi.org/10.11613/BM.2015.015)
6. <a id="ref-6" name="ref-6"></a>R. A. Koestoer, N. Pancasaputra, I. Roihan, and Harinaldi, "A simple calibration methods of relative humidity sensor DHT22 for tropical climates based on Arduino data acquisition system," in *AIP Conference Proceedings*, vol. 2062, no. 1, art. 020009, Jan. 2019. doi: [10.1063/1.5086556](https://doi.org/10.1063/1.5086556)
7. <a id="ref-7" name="ref-7"></a>D. Yulizar et al., "Performance analysis comparison of DHT11, DHT22 and DS18B20 as temperature measurement," in *Proc. 7th Int. Conf. Science and Science Education (ICSES 2022)*, Advances in Physics Research, vol. 8, pp. 37–45, 2023. doi: [10.2991/978-94-6463-232-3_5](https://doi.org/10.2991/978-94-6463-232-3_5)
8. <a id="ref-8" name="ref-8"></a>F. Karagulian et al., "Review of the performance of low-cost sensors for air quality monitoring," *Atmosphere*, vol. 10, no. 9, art. 506, Aug. 2019. doi: [10.3390/atmos10090506](https://doi.org/10.3390/atmos10090506)
9. <a id="ref-9" name="ref-9"></a>J. Saini, M. Dutta, and G. Marques, "Indoor air quality monitoring systems based on Internet of Things: A systematic review," *International Journal of Environmental Research and Public Health*, vol. 17, no. 14, art. 4942, Jul. 2020. doi: [10.3390/ijerph17144942](https://doi.org/10.3390/ijerph17144942)
10. <a id="ref-10" name="ref-10"></a>J. B. Hammond et al., "The influence of operating room temperature and humidity on surgical site infection: A multisite ACS-NSQIP analysis," *The American Journal of Surgery*, vol. 226, no. 6, pp. 840–844, Dec. 2023. doi: [10.1016/j.amjsurg.2023.06.039](https://doi.org/10.1016/j.amjsurg.2023.06.039)
11. <a id="ref-11" name="ref-11"></a>F. W. Murray, "On the computation of saturation vapor pressure," *Journal of Applied Meteorology*, vol. 6, no. 1, pp. 203–204, Feb. 1967. doi: [`10.1175/1520-0450(1967)006<0203:OTCOSV>2.0.CO;2`](<https://doi.org/10.1175/1520-0450%281967%29006%3C0203:OTCOSV%3E2.0.CO;2>)
12. <a id="ref-12" name="ref-12"></a>O. Tetens, "Über einige meteorologische Begriffe," *Zeitschrift für Geophysik*, vol. 6, pp. 297–309, 1930.


## Disclaimers

This was the work I did for a course project for the subject "Experimental and Investigative Methods in Industry and Medicine" (**MEIIM**), Transilvania University of Brașov, 2025/2026. The original report was written in Romanian.

AI was used to help with the translation of the text used in the scripts, as well as the brainstorming for this experiment.