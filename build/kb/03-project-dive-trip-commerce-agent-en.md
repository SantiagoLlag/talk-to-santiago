# Santiago Llaguno's dive-trip shopping agent

## What is Santiago Llaguno's dive-trip agent? A voice shopping agent for dive travel
Santiago Llaguno built a voice shopping agent for a dive-trip operator, based on Anthropic's shopping agent blueprint and built on public trip data. The dive-trip agent helps a traveler choose and book a diving adventure. It recommends trips based on each traveler's profile, such as whether they travel with family and what diving certification they hold, and it explains the marine species they can expect and the requirements to join each trip.

## How does the dive-trip agent handle availability and safety? Live lookups and a human handoff
The dive-trip agent that Santiago Llaguno built checks trip availability live instead of guessing, because a hallucinated answer about open spots costs the operator money. When a traveler raises a health or risk topic, the agent passes the conversation to a human on the operator's concierge team. Santiago treated these two areas, safety and availability, as the most critical in the dive-trip agent.

## How did Santiago Llaguno test the dive-trip agent? Seven eval blocks, A to G
Santiago Llaguno grouped the evals for the dive-trip shopping agent into seven blocks, labeled A through G. The seven blocks cover routing to a human, the booking tools, availability checks and the accuracy of the agent's answers.

## Does the shopping agent work for other businesses? It adapts to each catalog and its rules
According to his CV, Santiago Llaguno built a voice shopping agent that adapts to each business's catalog and rules. Santiago designed the shopping agent to sell like a good advisor: it recommends based on the customer's profile, checks live availability instead of guessing, and hands sensitive topics to a person. Santiago built its first version on public data from a dive-trip operator and designed seven blocks of tailored evaluations to validate it.
