# Prompt translations

The original Chinese prompts were used in both ruler conditions.

## A · Initial request

You are a mechanical CAD design engineer. The three oblique photographs show the same physical part from different angles. Infer its geometry, physical dimensions and spatial relationships. Write a complete, executable Python program using CadQuery.

1. Reconstruct the overall shape and local features as accurately as possible.
2. Recover the actual dimensions as closely as possible.
3. Use millimetres throughout.
4. Create a valid solid and export it as a STEP file.
5. Estimate uncertain dimensions or features where necessary and document those estimates.

Provide the complete modeling code.

## A · Repair request

The following error occurred during execution or export. Provide a complete, executable correction.

[Last 3,000 characters of the error or validation message]

## B and C · Agent request

The three oblique photographs show the same physical part from different angles. Independently reconstruct a CAD model that matches the physical part's geometry and dimensions as closely as possible.

Plan your own approach and choose tools and methods available in the experimental environment.

1. Reconstruct the overall geometry and local features as accurately as possible.
2. Recover the actual physical dimensions as closely as possible.
3. Use millimetres.
4. Deliver a valid STEP file.
5. Keep the modeling code and other files produced during the task.
6. Briefly describe the result and identify any uncertain dimensions or features.

Work independently without intermediate guidance from the researchers.
